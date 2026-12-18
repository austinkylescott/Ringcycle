extends Node

# ---------------------------------------------------------------------------
# Calendar experiments: seeded Monte Carlo of monster lives on the real day
# clock (GM.advance_day). See docs/experiments/calendar-experiments.md.
#
#   godot --headless --quiet --path . res://scenes/sim/CalendarExperiments.tscn -- --mode=lives ...
#
# --mode=lives      Plays --games game seeds from --seed, --lives-per-game
#                   lives each, back to back in one game (each monster is born
#                   on its predecessor's death day). Options: --policy=daily|weekly,
#                   --order=<ORDERS key>. Writes <out>.csv (one row per life)
#                   and <out>_years.csv (one row per game year).
# --mode=surprise   Determinism and debuggability of ScheduleWriters.SURPRISE_MODE
#                   over --games seeds. Writes <out>.csv.
# --mode=summarize  Reads every CSV under --in and writes the Markdown summary
#                   to --out. --sections=titles writes only experiment 7.
#
# Runner-only prototypes (no gameplay code reads them): tentpole and
# tournament entries, the weekly plan, alternative hint leads, peak curves
# and lifespan distributions.
# ---------------------------------------------------------------------------

const REST_FATIGUE := CareerSimulator.REST_FATIGUE_THRESHOLD
const SHOW := "Show"
# A decision is meaningful when a show can be worked, or fatigue is in this
# band: training still pays but at a falling rate and with the rest threshold close.
const TRADEOFF_FATIGUE_MIN := 40.0

# Resolution orders for experiment 3. "current" is GM's default.
const ORDERS := {
	"current":                  [&"_age_monster", &"_tick_clock", &"_resolve_todays_entries", &"_tick_coaches", &"_tick_roster", &"_check_evolution", &"_week_boundary"],
	"resolve_before_tick":      [&"_age_monster", &"_resolve_todays_entries", &"_tick_clock", &"_tick_coaches", &"_tick_roster", &"_check_evolution", &"_week_boundary"],
	"age_after_resolve":        [&"_tick_clock", &"_resolve_todays_entries", &"_age_monster", &"_tick_coaches", &"_tick_roster", &"_check_evolution", &"_week_boundary"],
	"evolution_before_resolve": [&"_age_monster", &"_tick_clock", &"_check_evolution", &"_resolve_todays_entries", &"_tick_coaches", &"_tick_roster", &"_week_boundary"],
	"week_before_resolve":      [&"_age_monster", &"_tick_clock", &"_week_boundary", &"_resolve_todays_entries", &"_tick_coaches", &"_tick_roster", &"_check_evolution"],
}

# Experiment 4: months holding a tentpole (on the PLE day, week 4 day 7) or a
# tournament (all of week 2), per yearly count.
const TENTPOLE_MONTHS := {1: [12], 2: [6, 12], 4: [3, 6, 9, 12], 6: [2, 4, 6, 8, 10, 12]}
const TOURNAMENT_MONTHS := {1: [8], 2: [4, 10]}
const TENTPOLE_WEEK := 4
const TOURNAMENT_WEEK := 2

# Experiment 5: hint leads in days.
const HINT_LEADS := [7, 14, 28, 56, 112]

# Experiment 6: lifespan distributions (min, max days, uniform) and peak shapes.
const LIFESPANS := {"flat": [], "short": [1008, 1680], "long": [2688, 3360]}
const PEAK_SHAPES := ["fraction", "evolution", "plateau"]
const PEAK_FRACTION := 0.65
const PEAK_AFTER_EVOLUTION := 112
const PLATEAU := [0.55, 0.70]
const PEAK_HALF_WINDOW := 14
const PEAK_DENSITIES := [2, 4]

# Experiment 7: a PLE cycle is busy when the player worked at least this many
# of its 8 episodes (most of them).
const BUSY_EPISODES := 5

const SURPRISE_DAYS := 3 * GameClock.DAYS_PER_YEAR
const SCRAMBLE_SEED_OFFSET := 1_000_003

var _sim: CareerSimulator
var _args := {}

# --- lives mode state ---
var _policy := "daily"
var _game_seed := 0
var _life_index := 0
var _cur := {}                     # the living monster's record
var _rows: Array[Dictionary] = []
var _year_rows: Array[Dictionary] = []
var _plan := {}                    # absolute_day -> planned choice (weekly policy)
var _exp_years_written := 0
var _exp_entries_on := true
var _week_shows := {}              # promo_id -> Array["show_id@dow" | "ple@dow"] for the running week
var _year := {}                    # counters for the running game year
# Per-advance observations for experiment 3.
var _advance_evolved: Wrestler = null
var _advance_week_started: Wrestler = null
var _advance_push := false

# --- surprise mode state ---
var _fired_today: Array[String] = []
var _surprises_fired: Array[String] = []
var _surprises_seen_ahead := 0
var _pending_at_cut := 0


func _ready() -> void:
	_args = _parse_args()
	SL._close_session()
	_sim = CareerSimulator.new()
	add_child(_sim)
	var t0 := Time.get_ticks_msec()
	match _args.get("mode", "lives"):
		"lives":     _run_lives()
		"surprise":  _run_surprise()
		"summarize": _summarize()
	printerr("[CalendarExperiments] %s done in %.1f s" % [_args.get("mode", "lives"), (Time.get_ticks_msec() - t0) / 1000.0])
	get_tree().quit()


func _parse_args() -> Dictionary:
	var out := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and "=" in a:
			var kv := a.substr(2).split("=", true, 1)
			out[kv[0]] = kv[1]
	return out


# ===========================================================================
# Lives
# ===========================================================================

func _run_lives() -> void:
	_policy = _args.get("policy", "daily")
	var order: String = _args.get("order", "current")
	_exp_entries_on = _args.get("exp-entries", "1") == "1"
	var games := int(_args.get("games", "1"))
	var lives_per_game := int(_args.get("lives-per-game", "20"))
	var first_seed := int(_args.get("seed", "1"))
	var out: String = _args["out"]
	GM.day_steps.assign(ORDERS[order])

	GM.entry_fired.connect(_on_entry_fired)
	GM.wrestler_changed.connect(_on_wrestler_changed)
	GM.wrestler_died.connect(_on_wrestler_died)
	GM.evolution_triggered.connect(func(w: Wrestler, _s: String): _advance_evolved = w)
	GM.week_started.connect(func(w: Wrestler): _advance_week_started = w)
	GM.player_pushed.connect(func(_from, _to): _advance_push = true)
	GM.retire_available.connect(func(): _cur["prime_age"] = _age_now())
	SM.title_match_booked.connect(func(_t: TitleResource, _ids: Array):
		_year["ple_title_matches" if SM.todays_show().layer == ScheduledEntry.Layer.PLE else "episode_title_matches"] += 1)

	for g in games:
		_game_seed = first_seed + g
		_life_index = 0
		_exp_years_written = 0
		_week_shows.clear()
		_year = _new_year_counters(1)
		GM.new_game(_game_seed)
		if _exp_entries_on:
			_write_exp_entries_through(2)
		while _life_index < lives_per_game:
			_play_day()
		_rows[-1]["last_in_game"] = 1

	for r in _rows:
		r["policy"] = _policy
		r["order"] = order
	_write_csv(out + ".csv", _rows)
	_write_csv(out + "_years.csv", _year_rows)


func _play_day() -> void:
	var w := GM.current_wrestler_node
	var choice := _decide(w)
	_act(w, choice)

	_advance_evolved = null
	_advance_week_started = null
	_advance_push = false
	var died := GM.advance_day()

	var now := GM.absolute_day
	var nw := GM.current_wrestler_node
	if died:
		_cur["born_days_lived"] = nw.res.days_lived
	if not died and nw.res.stage != _cur["stage"]:
		_cur["stage"] = nw.res.stage
		if nw.res.stage == "Pro":
			_cur["pro_age"] = _age_now()
		else:
			_cur["legend_age"] = _age_now()
			_cur["legend_stage"] = nw.res.stage
	if nw.res.lifespan_days != _cur["end_day"] - now:
		_cur["countdown_mismatch_days"] += 1
	if GameClock.day_of_week(now) == 1:
		_close_week(now - 1)
	if now % GameClock.DAYS_PER_YEAR == 0:
		_close_year(now)
	if _exp_entries_on:
		_write_exp_entries_through(GameClock.year(now) + 1)


# --- decisions -------------------------------------------------------------

func _decide(w: Wrestler) -> String:
	if _policy == "weekly":
		if not _plan.has(GM.absolute_day):
			_make_plan(w)
		return _plan[GM.absolute_day][0]
	var f := w.get_stat("fatigue")
	var show := SM.todays_show()
	if _is_meaningful(show != null, f):
		_cur["meaningful"] += 1
	if show != null and f < REST_FATIGUE:
		return SHOW
	return _sim._choose_action(w, GM.day)


# One plan for today through day 7 of this week, from today's state, with
# fatigue and morale projected from each planned action's base delta.
func _make_plan(w: Wrestler) -> void:
	_plan.clear()
	_cur["plans"] += 1
	var promo := RM.promotion()
	var real_f := w.res.fatigue
	var real_m := w.res.morale
	var f := w.get_stat("fatigue")
	var m := w.get_stat("morale")
	var meaningful_week := false
	var today := GM.absolute_day
	for d in range(today, today + GameClock.DAYS_PER_WEEK - GameClock.day_of_week(today) + 1):
		var has_show := promo != null and GM.schedule.show_on(d, promo.id) != null
		if _is_meaningful(has_show, f):
			_cur["meaningful"] += 1
			meaningful_week = true
		var choice: String
		if has_show and f < REST_FATIGUE:
			choice = SHOW
			f += ShowManager.SHOW_FATIGUE_COST
		else:
			w.res.fatigue = int(f)
			w.res.morale = int(m)
			choice = _sim._choose_action(w, GameClock.day_of_week(d))
			var delta := _sim._ts.get_base_delta(choice)
			f += delta.get("fatigue", 0.0)
			m += delta.get("morale", 0.0)
		f = clampf(f, 0.0, 100.0)
		m = clampf(m, 0.0, 100.0)
		_plan[d] = [choice, has_show]
	w.res.fatigue = real_f
	w.res.morale = real_m
	if meaningful_week:
		_cur["meaningful_plans"] += 1


# Meaningful: a show can be worked, or fatigue sits in the trade-off band.
static func _is_meaningful(show_today: bool, fatigue: float) -> bool:
	return fatigue < REST_FATIGUE and (show_today or fatigue >= TRADEOFF_FATIGUE_MIN)


func _act(w: Wrestler, choice: String) -> void:
	var today := GM.absolute_day
	var show := SM.todays_show()
	var tired := w.get_stat("fatigue") >= REST_FATIGUE
	if _policy == "weekly":
		# The plan assumed a different show day. The one promotion's show days
		# never move, so this stays a check.
		if _plan[today][1] != (show != null):
			_cur["week_show_forced"] = true
		if tired and choice != "Rest":
			_cur["week_fatigue_forced"] = true
			_cur["overworked_days"] += 1
	if choice == SHOW and show == null:
		choice = "Rest"
	if choice == SHOW:
		var ple := show.layer == ScheduledEntry.Layer.PLE
		var shot := _player_title_match(false)
		var held := _titles_held()
		SM.run_show()
		if shot:
			_cur["shots_worked"] += 1
		_cur["title_wins"] += _titles_held().filter(func(t: TitleResource): return not t in held).size()
		_cur["ple" if ple else "tv"] += 1
		_cur["show_days"].append(today)
		if ple:
			_cur["ple_days"].append(today)
		_cur["last_show_day"] = today
	else:
		if show != null:
			_cur["ple_skipped" if show.layer == ScheduledEntry.Layer.PLE else "tv_skipped"] += 1
		_sim._ts.apply_training(w, choice)
		_cur["rest" if choice == "Rest" else "train"] += 1
	_cur["actions"] += 1
	_cur["last_action_day"] = today


func _close_week(last_day: int) -> void:
	if _cur.get("week_show_forced", false):
		_cur["weeks_show_forced"] += 1
	if _cur.get("week_fatigue_forced", false):
		_cur["weeks_fatigue_forced"] += 1
	_cur["week_show_forced"] = false
	_cur["week_fatigue_forced"] = false
	# Placement check: the promotion's shows in the week that just ended.
	var week_start := last_day - GameClock.DAYS_PER_WEEK + 1
	if week_start >= 0:
		var promo := RM.promotion()
		var expected := _expected_week(promo, GameClock.week_of_month(last_day) == promo.ple_week)
		var got: Array = _week_shows.get(promo.id, [])
		got.sort()
		if got != expected:
			_year["placement_violations"] += 1
		_year["promo_weeks_checked"] += 1
	_week_shows.clear()


# What a week of the promotion's calendar should hold, as _slot() names:
# each show's episode on its weekday, and in a PLE week the PLE on day 7 in
# place of any episode that day.
static func _expected_week(promo: PromotionResource, ple_week: bool) -> Array:
	var out: Array = []
	for show in promo.shows:
		if not (ple_week and show.weekday == GameClock.DAYS_PER_WEEK):
			out.append("%s@%d" % [show.id, show.weekday])
	if ple_week:
		out.append("ple@%d" % GameClock.DAYS_PER_WEEK)
	out.sort()
	return out


# A fired TV or PLE entry as "show_id@dow", or "ple@dow".
static func _slot(e: ScheduledEntry) -> String:
	return "%s@%d" % [e.payload.get("show_id", e.kind), GameClock.day_of_week(e.absolute_day)]


func _close_year(now: int) -> void:
	_year["days"] = GameClock.DAYS_PER_YEAR
	_year_rows.append(_year)
	_year = _new_year_counters(GameClock.year(now))


func _new_year_counters(y: int) -> Dictionary:
	return {"game_seed": _game_seed, "year": y, "surprises": 0, "tv": 0, "ple": 0,
		"placement_violations": 0, "promo_weeks_checked": 0, "deaths": 0, "days": 0,
		"episode_title_matches": 0, "ple_title_matches": 0}


# --- signals ---------------------------------------------------------------

func _on_wrestler_changed(w: Wrestler) -> void:
	var birth := GM.absolute_day
	_plan.clear()
	_cur = {
		"game_seed": _game_seed, "life": _life_index, "w": w,
		"birth_day": birth, "lifespan_rolled": w.res.lifespan_days,
		"end_day": birth + w.res.lifespan_days,
		"species": w.res.species.id if w.res.species != null else "",
		"stage": w.res.stage, "pro_age": -1, "legend_age": -1, "legend_stage": "", "prime_age": -1,
		"actions": 0, "train": 0, "rest": 0, "tv": 0, "ple": 0, "tv_skipped": 0, "ple_skipped": 0,
		"meaningful": 0, "plans": 0, "meaningful_plans": 0, "overworked_days": 0,
		"weeks_show_forced": 0, "weeks_fatigue_forced": 0,
		"show_days": [], "ple_days": [], "last_show_day": -1, "last_action_day": -1,
		"surprises": 0, "hint_day": -1, "countdown_mismatch_days": 0, "last_in_game": 0, "born_days_lived": w.res.days_lived,
		"tent": {1: 0, 2: 0, 4: 0, 6: 0}, "tourn": {1: 0, 2: 0},
		"ple_cycles": 0, "elig_cycles": 0, "elig_shots": 0, "busy_cycles": 0, "busy_picture": 0, "busy_outright": 0,
		"busy_shots": 0, "shots_worked": 0, "title_wins": 0, "champion_defenses": 0, "picture": 0, "outright": 0,
	}
	# Strategy roll as CareerSimulator.simulate_days does it.
	_sim._is_specialist = GM.rng.randf() < CareerSimulator.SPECIALIST_STRATEGY_CHANCE
	_sim._specialist_stat = ""
	_sim._neglect_stat = ""
	if _sim._is_specialist:
		var stats := StatDefs.CORE.duplicate()
		GM.rng_shuffle(stats)
		_sim._specialist_stat = stats[0]
		_sim._neglect_stat = stats[1]
	_cur["strategy"] = "specialist" if _sim._is_specialist else "balanced"
	_cur["neglect"] = _sim._neglect_stat


func _on_wrestler_died(w: Wrestler) -> void:
	var c := _cur
	var death := GM.absolute_day
	c["death_day"] = death
	c["days_lived"] = w.res.days_lived
	c["fame"] = int(w.get_stat("fame"))
	c["stress"] = snappedf(w.res.career_stress_accumulated, 0.001)
	c["core_sum"] = _core_sum(w)
	c["final_stage"] = w.res.stage
	c["evolved_on_death_advance"] = 1 if _advance_evolved == w else 0
	c["week_started_to_dying"] = 1 if _advance_week_started == w else 0
	c["push_on_death_advance"] = 1 if _advance_push else 0
	c["death_dow"] = GameClock.day_of_week(death)
	c["show_on_death_day"] = 1 if c["last_show_day"] == death else 0
	c["leaks"] = _view_leaks(death)
	for flag in ["show", "fatigue"]:
		if c.get("week_%s_forced" % flag, false):
			c["weeks_%s_forced" % flag] += 1
		c.erase("week_%s_forced" % flag)
	for n in c["tent"]:
		c["tent%d" % n] = c["tent"][n]
	for n in c["tourn"]:
		c["tourn%d" % n] = c["tourn"][n]
	_hint_columns(c)
	_peak_columns(c)
	for k in ["w", "show_days", "ple_days", "tent", "tourn", "stage", "end_day", "picture", "outright"]:
		c.erase(k)
	_rows.append(c)
	_year["deaths"] += 1
	_life_index += 1


func _on_entry_fired(e: ScheduledEntry) -> void:
	var today := GM.absolute_day
	match e.layer:
		ScheduledEntry.Layer.TV, ScheduledEntry.Layer.PLE:
			_week_shows.get_or_add(e.owner_id, []).append(_slot(e))
			_year["ple" if e.kind == "ple" else "tv"] += 1
			if e.layer == ScheduledEntry.Layer.PLE:
				_close_title_cycle()
			elif _cur["picture"] == 0 and Titles.is_contender_night(today, RM.promotion().ple_week) and _in_title_picture():
				# The night that first puts the player in the picture: contender
				# outright, or booked into a No. 1 Contender's match.
				_cur["picture"] = 1
				if RM.promotion().titles().any(func(t: TitleResource): return t.contender_id == GM.PLAYER_ID):
					_cur["outright"] = 1
		ScheduledEntry.Layer.SURPRISE:
			_cur["surprises"] += 1
			_year["surprises"] += 1
		ScheduledEntry.Layer.TENTPOLE:
			if e.absolute_day == today and e.kind in ["exp_tentpole", "exp_tournament"]:
				var key := "tent" if e.kind == "exp_tentpole" else "tourn"
				for n in e.payload["counts"]:
					_cur[key][n] += 1
		ScheduledEntry.Layer.MONSTER_CLOCK:
			if e.kind == "hint" and _cur["hint_day"] < 0:
				_cur["hint_day"] = today


# --- titles (experiment 7) --------------------------------------------------

# Runs as each PLE's entry fires, after it booked the PLE's title matches.
# Counts the cycle that ends here for the living wrestler: eligible for a
# title, busy (worked BUSY_EPISODES of the 28 days' episodes), in the title
# picture (a No. 1 Contender's match or the contender outright), with a
# title shot booked, defending a title.
func _close_title_cycle() -> void:
	var res := GM.current_wrestler_node.res
	var holds_midcard := RM.promotion().holds(GM.PLAYER_ID, "midcard")
	var eligible := Titles.KINDS.keys().any(func(k: String): return Titles.is_eligible(k, res.card_position, holds_midcard))
	var today := GM.absolute_day
	var worked := res.episodes_worked.filter(func(ep: Array): return ep[0] > today - Titles.SHOW_CHOICE_DAYS).size()
	var shot := 1 if _player_title_match(false) else 0
	_cur["ple_cycles"] += 1
	if eligible:
		_cur["elig_cycles"] += 1
		_cur["elig_shots"] += shot
		if worked >= BUSY_EPISODES:
			_cur["busy_cycles"] += 1
			_cur["busy_picture"] += _cur["picture"]
			_cur["busy_outright"] += _cur["outright"]
			_cur["busy_shots"] += shot
	if _player_title_match(true):
		_cur["champion_defenses"] += 1
	_cur["picture"] = 0
	_cur["outright"] = 0


# True when a title match today has the player challenging (or defending,
# with as_champion).
func _player_title_match(as_champion: bool) -> bool:
	return RM.promotion().titles().any(func(t: TitleResource):
		return t.booked.get("kind") == "title" and t.booked["day"] == GM.absolute_day \
			and GM.PLAYER_ID in t.booked["ids"] and (t.champion_id == GM.PLAYER_ID) == as_champion)


func _in_title_picture() -> bool:
	return RM.promotion().titles().any(func(t: TitleResource):
		return t.contender_id == GM.PLAYER_ID or (t.booked.get("kind") == "contender" and GM.PLAYER_ID in t.booked["ids"]))


func _titles_held() -> Array:
	return RM.promotion().titles().filter(func(t: TitleResource): return t.champion_id == GM.PLAYER_ID)


# --- runner-only entries (experiment 4) -----------------------------------

func _write_exp_entries_through(last_year: int) -> void:
	while _exp_years_written < last_year:
		_exp_years_written += 1
		var y := _exp_years_written
		for spec in [["exp_tentpole", TENTPOLE_MONTHS, TENTPOLE_WEEK, 7, 1], ["exp_tournament", TOURNAMENT_MONTHS, TOURNAMENT_WEEK, 1, 7]]:
			var by_day := {}
			for n in spec[1]:
				for m in spec[1][n]:
					by_day.get_or_add(GameClock.day_for(y, m, spec[2], spec[3]), []).append(n)
			for d in by_day:
				GM.schedule.add(ScheduledEntry.create(
					d, ScheduledEntry.Layer.TENTPOLE, ScheduledEntry.Visibility.PUBLIC, spec[0],
					ScheduledEntry.OWNER_WORLD, {"counts": by_day[d]}, spec[4]
				))


static func _tentpole_days(n: int, from_day: int, to_day: int) -> Array[int]:
	var out: Array[int] = []
	for y in range(GameClock.year(maxi(from_day, 0)), GameClock.year(maxi(to_day, 0)) + 1):
		for m in TENTPOLE_MONTHS[n]:
			var d := GameClock.day_for(y, m, TENTPOLE_WEEK, 7)
			if d >= from_day and d <= to_day:
				out.append(d)
	return out


# --- experiment 5: hint leads ----------------------------------------------

func _hint_columns(c: Dictionary) -> void:
	var death: int = c["death_day"]
	var birth: int = c["birth_day"]
	for k in HINT_LEADS:
		var hint := maxi(birth + 1, death - k)
		var p := "hint%d_" % k
		c[p + "shows"] = c["show_days"].filter(func(d: int): return d >= hint).size()
		c[p + "ples"] = c["ple_days"].filter(func(d: int): return d >= hint).size()
		c[p + "after_prime"] = 1 if c["prime_age"] >= 0 and hint >= birth + c["prime_age"] else 0
		c[p + "ple_week"] = 1 if GameClock.week_of_month(hint) == 4 else 0
		for n in PEAK_DENSITIES:
			c[p + "tent%d" % n] = _tentpole_days(n, hint, death - 1).size()
			var wk_start := hint - GameClock.day_of_week(hint) + 1
			c[p + "tent%d_week" % n] = 1 if not _tentpole_days(n, wk_start, wk_start + 6).is_empty() else 0
	# The game's own first hint (ScheduleWriters.HINT_STAGES[0]).
	c["game_hint_lead"] = death - c["hint_day"] if c["hint_day"] >= 0 else -1


# --- experiment 6: peak curves x lifespan distributions ---------------------

func _peak_columns(c: Dictionary) -> void:
	var birth: int = c["birth_day"]
	var lived: int = c["death_day"] - birth
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([_game_seed, c["life"], "lifespan"])
	for dist in LIFESPANS:
		var span: Array = LIFESPANS[dist]
		var life_len: int = c["lifespan_rolled"] if span.is_empty() else rng.randi_range(span[0], span[1])
		# Evolution ages are those of the simulated life; past its real death
		# they are unknown (censored), which only matters for longer lifespans.
		var evo := -1
		for age in [c["legend_age"], c["pro_age"]]:
			if age >= 0 and age < life_len:
				evo = age
				break
		if dist == "long":
			c["censored_long"] = 1 if c["legend_age"] < 0 and life_len > lived else 0
		for shape in PEAK_SHAPES:
			var a: int
			var b: int
			match shape:
				"fraction":
					var p := roundi(PEAK_FRACTION * life_len)
					a = p - PEAK_HALF_WINDOW
					b = p + PEAK_HALF_WINDOW
				"evolution":
					var p := mini(evo + PEAK_AFTER_EVOLUTION, life_len - PEAK_HALF_WINDOW) if evo >= 0 \
						else roundi(PEAK_FRACTION * life_len)
					a = p - PEAK_HALF_WINDOW
					b = p + PEAK_HALF_WINDOW
					c["peak_no_evolution_" + dist] = 1 if evo < 0 else 0
				"plateau":
					a = roundi(PLATEAU[0] * life_len)
					b = roundi(PLATEAU[1] * life_len)
			b = mini(b, life_len - 1)
			for n in PEAK_DENSITIES:
				var hit := not _tentpole_days(n, birth + a, birth + b).is_empty()
				c["peak_%s_%s_n%d" % [shape, dist, n]] = 1 if hit else 0
		c["life_len_" + dist] = life_len


# --- helpers ---------------------------------------------------------------

func _age_now() -> int:
	return GM.absolute_day - _cur["birth_day"]


func _core_sum(w: Wrestler) -> int:
	var s := 0
	for stat in StatDefs.CORE:
		s += int(w.get_stat(stat))
	return s


# Entries in the player view that must never be there: HIDDEN, or HINTED before its day.
func _view_leaks(today: int) -> int:
	var n := 0
	for e in GM.schedule.player_view(maxi(0, today - 28), today + GameClock.DAYS_PER_YEAR, today):
		if e.visibility == ScheduledEntry.Visibility.HIDDEN \
				or (e.visibility == ScheduledEntry.Visibility.HINTED and e.absolute_day > today):
			n += 1
	return n


# ===========================================================================
# Surprise timing (experiment 2)
# ===========================================================================

# Per seed: an uninterrupted trace, the same run with a save/load at a random
# day, and the same run with one changed action at that day. Run once per
# SURPRISE_MODE value.
func _run_surprise() -> void:
	var games := int(_args.get("games", "100"))
	var first_seed := int(_args.get("seed", "1"))
	var mode: String = ScheduleWriters.SurpriseMode.keys()[ScheduleWriters.SURPRISE_MODE]
	GM.entry_fired.connect(_on_surprise_entry_fired)
	var year_len := GameClock.DAYS_PER_YEAR
	var rows: Array[Dictionary] = []
	for g in games:
		var s := first_seed + g
		var pick := RandomNumberGenerator.new()
		pick.seed = hash([s, "surprise"])
		var save_day := pick.randi_range(1, SURPRISE_DAYS - 1)
		var nudge_day := pick.randi_range(30, year_len - 30)   # always in season 1
		var through_disk := g % 2 == 1

		var base := _surprise_trace(s, -1, false, -1, nudge_day)
		var base_surprises := _surprises_fired.duplicate()
		var row := {
			"seed": s, "mode": mode, "save_day": save_day, "through_disk": 1 if through_disk else 0,
			"surprises": base_surprises.size(),
			"seen_ahead": _surprises_seen_ahead,
			"pending_hidden_at_nudge": _pending_at_cut,
			"nudge_day": nudge_day,
		}
		row["reload_identical"] = 1 if _surprise_trace(s, save_day, through_disk, -1, -1) == base else 0
		_surprise_trace(s, -1, false, nudge_day, -1)
		# After one changed action in season 1: surprises in the rest of
		# season 1, in season 2, and in season 3 that differ from the base run.
		var bounds := [nudge_day, year_len, 2 * year_len, 3 * year_len + 1]
		for i in 3:
			row["season%d_after_nudge" % (i + 1)] = _count_between(base_surprises, bounds[i], bounds[i + 1])
			row["season%d_changed" % (i + 1)] = _diff_after(base_surprises, _surprises_fired, bounds[i], bounds[i + 1])
		rows.append(row)
	_write_csv(_args["out"] + ".csv", rows)


# Plays SURPRISE_DAYS days with the balanced policy (no strategy roll, so the
# runner draws nothing GM.rng does not save). save_at >= 0: save there,
# scramble with another seed, load, go on. nudge_at >= 0: change that day's
# action. count_at >= 0: count the HIDDEN surprises already pending that day.
func _surprise_trace(s: int, save_at: int, through_disk: bool, nudge_at: int, count_at: int) -> Array[String]:
	_surprises_fired.clear()
	_surprises_seen_ahead = 0
	_sim._is_specialist = false
	GM.new_game(s)
	var trace: Array[String] = []
	var save_path := "user://calendar_experiments_%d.json" % s
	for _i in SURPRISE_DAYS:
		var today := GM.absolute_day
		if today == count_at:
			_pending_at_cut = _pending_hidden_surprises(today)
		if today == save_at:
			var snap := {}
			if through_disk:
				GM.save_to_file(save_path)
			else:
				snap = GM.save_state()
			GM.new_game(s + SCRAMBLE_SEED_OFFSET)
			for _j in 10:
				_surprise_day(-1)
			if through_disk:
				GM.load_from_file(save_path)
				DirAccess.remove_absolute(ProjectSettings.globalize_path(save_path))
			else:
				GM.load_state(snap)
		# Inspectability: is tomorrow's surprise already on the calendar?
		for e in GM.schedule.entries_on(today + 1):
			if e.layer == ScheduledEntry.Layer.SURPRISE:
				_surprises_seen_ahead += 1
		trace.append(_surprise_day(nudge_at))
	return trace


func _surprise_day(nudge_at: int) -> String:
	var w := GM.current_wrestler_node
	var show := SM.todays_show()
	var choice := SHOW if show != null and w.get_stat("fatigue") < REST_FATIGUE else _sim._choose_action(w, GM.day)
	if GM.absolute_day == nudge_at:
		choice = "Conditioning" if choice == "Rest" or choice == SHOW else "Rest"
	if choice == SHOW:
		SM.run_show()
	else:
		_sim._ts.apply_training(w, choice)
	_fired_today.clear()
	var died := GM.advance_day()
	var stats: Array[String] = []
	for key in StatDefs.CORE:
		stats.append(str(int(GM.current_wrestler_node.get_stat(key))))
	var nw := GM.current_wrestler_node
	return "%d|%s|%s|%d|%d|%d|%s|%s" % [
		GM.absolute_day, ",".join(_fired_today), nw.get_stage(), int(nw.get_stat("days_lived")),
		int(nw.get_stat("lifespan_days")), int(nw.get_stat("fame")), ",".join(stats), "died" if died else "",
	]


func _on_surprise_entry_fired(e: ScheduledEntry) -> void:
	_fired_today.append("%s:%s" % [e.kind, e.owner_id])
	if e.layer == ScheduledEntry.Layer.SURPRISE:
		_surprises_fired.append("%d:%s" % [e.absolute_day, e.kind])


func _pending_hidden_surprises(after_day: int) -> int:
	var n := 0
	for e in GM.schedule.entries_for(ScheduledEntry.OWNER_WORLD):
		if e.layer == ScheduledEntry.Layer.SURPRISE and e.absolute_day > after_day:
			n += 1
	return n


static func _day_of(tag: String) -> int:
	return int(tag.get_slice(":", 0))


static func _count_between(tags: Array, from_day: int, to_day: int) -> int:
	return tags.filter(func(t: String): return _day_of(t) > from_day and _day_of(t) < to_day).size()


# Surprises in (from_day, to_day) present in one run and not the other.
static func _diff_after(a: Array, b: Array, from_day: int, to_day: int) -> int:
	var in_range := func(t: String): return _day_of(t) > from_day and _day_of(t) < to_day
	var sa := a.filter(in_range)
	var sb := b.filter(in_range)
	return sa.filter(func(t): return not t in sb).size() + sb.filter(func(t): return not t in sa).size()


# ===========================================================================
# Output
# ===========================================================================

func _write_csv(path: String, rows: Array) -> void:
	if rows.is_empty():
		_write_text(path, "")
		return
	var cols: Array = rows[0].keys()
	var lines := PackedStringArray([",".join(cols)])
	for r in rows:
		var cells := PackedStringArray()
		for col in cols:
			cells.append(str(r.get(col, "")))
		lines.append(",".join(cells))
	_write_text(path, "\n".join(lines) + "\n")


func _write_text(path: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_error("CalendarExperiments: cannot write %s" % path)
		return
	f.store_string(text)
	f.close()


# ===========================================================================
# Summary: reads <in>/<tag>_s<i>.csv shards, writes Markdown to --out and the
# merged per-life CSVs of --merge tags to --merge-dir.
# ===========================================================================

const ORDER_TAGS := ["daily", "order_resolve_before_tick", "order_age_after_resolve",
	"order_evolution_before_resolve", "order_week_before_resolve"]
const BAND := [25.0, 60.0]

var _md := PackedStringArray()


func _summarize() -> void:
	var dir: String = _args["in"]
	var daily := _load_tag(dir, "daily")
	var weekly := _load_tag(dir, "weekly")
	var years := _load_tag(dir, "daily", "_years")
	for tag in String(_args.get("merge", "")).split(",", false):
		_write_split(_args["merge-dir"].path_join("calendar_experiments_%s" % tag), _load_tag(dir, tag))

	_md.append("# Calendar experiments: generated summary\n")
	_md.append("Written by `scripts/sim/calendar_experiments.gd --mode=summarize`. Every number below is measured; the interpretation is in `docs/experiments/calendar-experiments.md`.\n")
	if _args.get("sections", "all") != "titles":
		_section_done_means(daily, years)
		_section_cadence(daily, weekly)
		_section_surprise(dir)
		_section_orders(dir)
		_section_density(daily)
		_section_hints(daily)
		_section_peaks(daily)
	_section_titles(daily, years)
	_section_title_sweep(dir)
	_write_text(_args["out"], "\n".join(_md) + "\n")


func _load_tag(dir: String, tag: String, suffix: String = "") -> Array[Dictionary]:
	var rows: Array[Dictionary] = []
	var re := RegEx.create_from_string("^%s_s\\d+%s\\.csv$" % [tag, suffix])
	var files := Array(DirAccess.get_files_at(dir))
	files.sort()
	for name in files:
		if re.search(name) == null:
			continue
		var fa := FileAccess.open(dir.path_join(name), FileAccess.READ)
		var header := fa.get_csv_line()
		while not fa.eof_reached():
			var cells := fa.get_csv_line()
			if cells.size() != header.size():
				continue
			var r := {}
			for i in header.size():
				r[header[i]] = cells[i]
			rows.append(r)
	return rows


static func _f(r: Dictionary, key: String) -> float:
	return float(r[key])


func _vals(rows: Array, key: String, keep := Callable()) -> Array:
	var v := []
	for r in rows:
		if keep.is_valid() and not keep.call(r):
			continue
		v.append(_f(r, key))
	v.sort()
	return v


static func _pct(sorted: Array, p: float) -> float:
	if sorted.is_empty():
		return NAN
	return sorted[clampi(int(ceil(p / 100.0 * sorted.size())) - 1, 0, sorted.size() - 1)]


static func _sum(v: Array) -> float:
	var t := 0.0
	for x in v:
		t += x
	return t


static func _mean(v: Array) -> float:
	if v.is_empty():
		return NAN
	var t := 0.0
	for x in v:
		t += x
	return t / v.size()


static func _share(rows: Array, pred: Callable) -> float:
	if rows.is_empty():
		return NAN
	return 100.0 * rows.filter(pred).size() / rows.size()


static func _g(x: float) -> String:
	if is_nan(x):
		return "-"
	if absf(x - roundf(x)) < 0.05:
		return str(int(roundf(x)))
	return "%.1f" % x


func _dist_header(first: String) -> void:
	_md.append("| %s | n | p5 | p25 | p50 | p75 | p95 | mean |" % first)
	_md.append("|---|---|---|---|---|---|---|---|")


func _dist_row(label: String, v: Array, extra: String = "") -> void:
	_md.append("| %s | %d | %s | %s | %s | %s | %s | %s |%s" % [label, v.size(),
		_g(_pct(v, 5)), _g(_pct(v, 25)), _g(_pct(v, 50)), _g(_pct(v, 75)), _g(_pct(v, 95)), _g(_mean(v)), extra])


func _table(header: Array, rows: Array) -> void:
	_md.append("| " + " | ".join(header) + " |")
	_md.append("|" + "---|".repeat(header.size()))
	for r in rows:
		_md.append("| " + " | ".join(r.map(func(x): return x if x is String else _g(x))) + " |")
	_md.append("")


func _section_done_means(daily: Array, years: Array) -> void:
	var games := {}
	for r in daily:
		games[r["game_seed"]] = true
	_md.append("## Done-means distributions (daily policy, current order)\n")
	_md.append("%d lives in %d games of %d lives; each monster is born on its predecessor's death day.\n" % [
		daily.size(), games.size(), daily.size() / maxi(games.size(), 1)])
	_md.append("| Metric | n | p5 | p25 | p50 | p75 | p95 | mean | operator target |")
	_md.append("|---|---|---|---|---|---|---|---|---|")
	var tbd := " TBD |"
	_dist_row("Lifespan (days)", _vals(daily, "days_lived"), tbd)
	_dist_row("Lifespan (years of 336 days)", _vals(daily, "days_lived").map(func(x): return x / GameClock.DAYS_PER_YEAR), tbd)
	_dist_row("TV appearances per life", _vals(daily, "tv"), tbd)
	_dist_row("PLE appearances per life", _vals(daily, "ple"), tbd)
	for n in TENTPOLE_MONTHS:
		_dist_row("Tentpoles alive for, %d/yr" % n, _vals(daily, "tent%d" % n), tbd)
	_dist_row("Surprises per life", _vals(daily, "surprises"), tbd)
	var full_years := years.filter(func(y): return int(y["days"]) == GameClock.DAYS_PER_YEAR)
	_dist_row("Surprises per game year", _vals(full_years, "surprises"), tbd)
	_md.append("")
	var placement := 0
	var checked := 0
	for y in years:
		placement += int(y["placement_violations"])
		checked += int(y["promo_weeks_checked"])
	var late_hints := daily.filter(func(r): return int(r["game_hint_lead"]) < int(ScheduleWriters.HINT_STAGES[0]["lead"])).size()
	_table(["Check over the daily run", "violations", "checked"], [
		["Show placement: each show's episode on its weekday, PLE only on week 4 day 7 (promotion-weeks)", placement, checked],
		["Game years simulated (full years)", 0, full_years.size()],
		["HIDDEN or unreached HINTED entries in player_view at each death", _sum(_vals(daily, "leaks")), daily.size()],
		["Deaths without a hint >= %d days before" % int(ScheduleWriters.HINT_STAGES[0]["lead"]), late_hints, daily.size()],
		["Days where lifespan_days != lifespan_end - today", _sum(_vals(daily, "countdown_mismatch_days")), daily.size()],
	])


func _section_cadence(daily: Array, weekly: Array) -> void:
	_md.append("## Experiment 1: per-day choice vs one weekly plan\n")
	var cols := [daily, weekly]
	var rows := []
	var mean_of := func(key: String): return cols.map(func(rs): return _mean(_vals(rs, key)))
	rows.append(["Lives"] + cols.map(func(rs): return float(rs.size())))
	rows.append(["Decision points per life (days / weekly plans)"] + [_mean(_vals(daily, "actions")), _mean(_vals(weekly, "plans"))])
	rows.append(["Actions per life (days acted)"] + mean_of.call("actions"))
	rows.append(["Meaningful decisions per life (see definition)"] + mean_of.call("meaningful"))
	rows.append(["Decision points with >= 1 meaningful decision, %"] + [
		100.0 * _mean(_vals(daily, "meaningful")) / _mean(_vals(daily, "actions")),
		100.0 * _mean(_vals(weekly, "meaningful_plans")) / _mean(_vals(weekly, "plans"))])
	rows.append(["TV worked per life"] + mean_of.call("tv"))
	rows.append(["TV skipped per life (fatigue >= 70 or not planned)"] + mean_of.call("tv_skipped"))
	rows.append(["PLE worked per life"] + mean_of.call("ple"))
	rows.append(["PLE skipped per life"] + mean_of.call("ple_skipped"))
	rows.append(["Weeks a show day changed under the plan (promotion moved mid-week)"] + mean_of.call("weeks_show_forced"))
	rows.append(["Weeks fatigue >= 70 hit a planned non-rest day"] + mean_of.call("weeks_fatigue_forced"))
	rows.append(["Days acted at fatigue >= 70 (overwork)"] + mean_of.call("overworked_days"))
	rows.append(["Reached Pro, %"] + cols.map(func(rs): return _share(rs, func(r): return int(r["pro_age"]) >= 0)))
	rows.append(["Reached a Legend stage, %"] + cols.map(func(rs): return _share(rs, func(r): return r["legend_stage"] != "")))
	for st in ["Legend_A", "Legend_B", "Legend_C"]:
		rows.append(["  %s, %%" % st] + cols.map(func(rs): return _share(rs, func(r): return r["legend_stage"] == st)))
	rows.append(["Rookie->Pro age, p50"] + cols.map(func(rs): return _pct(_vals(rs, "pro_age", func(r): return int(r["pro_age"]) >= 0), 50)))
	rows.append(["Pro->Legend age, p50"] + cols.map(func(rs): return _pct(_vals(rs, "legend_age", func(r): return int(r["legend_age"]) >= 0), 50)))
	rows.append(["Fame at death, mean"] + mean_of.call("fame"))
	rows.append(["Core-stat sum at death, p50"] + cols.map(func(rs): return _pct(_vals(rs, "core_sum"), 50)))
	rows.append(["Career stress at death, mean"] + cols.map(func(rs): return snappedf(_mean(_vals(rs, "stress")), 0.001)))
	_table(["Metric", "daily", "weekly"], rows)


func _section_surprise(dir: String) -> void:
	_md.append("## Experiment 2: surprise timing\n")
	var rows := []
	for mode in ["PREROLL_SEASON", "ROLL_ON_DAY"]:
		var rs := _load_tag(dir, "surprise_" + mode)
		if rs.is_empty():
			continue
		var total := _sum(_vals(rs, "surprises"))
		var row := [mode, float(rs.size()),
			_share(rs, func(r): return r["reload_identical"] == "1"),
			total / rs.size(),
			100.0 * _sum(_vals(rs, "seen_ahead")) / maxf(total, 1.0),
			_mean(_vals(rs, "pending_hidden_at_nudge"))]
		for s in [1, 2, 3]:
			var after := _sum(_vals(rs, "season%d_after_nudge" % s))
			var changed := _sum(_vals(rs, "season%d_changed" % s))
			row.append("%s / %s" % [_g(changed), _g(after)])
		rows.append(row)
	_table(["Mode", "seeds", "save/load trace identical, %", "surprises per 3-year run", "fired surprises on the calendar the day before, %",
		"HIDDEN surprises pending at the nudge day", "season 1 changed / after nudge", "season 2 changed / total", "season 3 changed / total"], rows)


func _section_orders(dir: String) -> void:
	_md.append("## Experiment 3: resolution order inside advance_day\n")
	var runs := []
	for tag in ORDER_TAGS:
		runs.append(_load_tag(dir, tag))
	var names := ORDER_TAGS.map(func(t): return "current" if t == "daily" else t.trim_prefix("order_"))
	var not_first := func(r): return r["life"] != "0"
	var rows := []
	var per := func(label: String, f: Callable): rows.append([label] + runs.map(f))
	per.call("Lives", func(rs): return float(rs.size()))
	per.call("Days acted minus rolled lifespan, mean", func(rs): return _mean(rs.map(func(r): return _f(r, "actions") - _f(r, "lifespan_rolled"))))
	per.call("days_lived at death minus rolled lifespan, mean", func(rs): return _mean(rs.map(func(r): return _f(r, "days_lived") - _f(r, "lifespan_rolled"))))
	per.call("Newborn days_lived after its birth advance, mean", func(rs): return _mean(_vals(rs, "born_days_lived", not_first)))
	per.call("Days per life where lifespan_days != end - today, mean", func(rs): return _mean(_vals(rs, "countdown_mismatch_days")))
	per.call("Lives whose last action was a show on the lifespan_end day, %", func(rs): return _share(rs, func(r): return r["show_on_death_day"] == "1"))
	per.call("Evolutions in the advance that killed the monster", func(rs): return float(rs.filter(func(r): return r["evolved_on_death_advance"] == "1").size()))
	per.call("Deaths on week day 1", func(rs): return float(rs.filter(func(r): return r["death_dow"] == "1").size()))
	per.call("  of those, week_started sent to the dying monster", func(rs): return float(rs.filter(func(r): return r["week_started_to_dying"] == "1").size()))
	per.call("Pushes in the advance that killed the monster", func(rs): return float(rs.filter(func(r): return r.get("push_on_death_advance", "0") == "1").size()))
	per.call("Reached a Legend stage, %", func(rs): return _share(rs, func(r): return r["final_stage"].begins_with("Legend")))
	per.call("TV worked per life, mean", func(rs): return _mean(_vals(rs, "tv")))
	per.call("PLE worked per life, mean", func(rs): return _mean(_vals(rs, "ple")))
	_table(["Observable"] + names, rows)


func _section_density(daily: Array) -> void:
	_md.append("## Experiment 4: big events per life by tentpole and tournament density\n")
	_md.append("Tentpoles sit on the PLE day of evenly spaced months; a tournament fills week 2 of its month. An event counts when the monster is alive on its first day.\n")
	var lived_years := _sum(_vals(daily, "days_lived")) / GameClock.DAYS_PER_YEAR
	var rows := []
	for n in TENTPOLE_MONTHS:
		for t in [0, 1, 2]:
			var v := daily.map(func(r): return _f(r, "tent%d" % n) + (0.0 if t == 0 else _f(r, "tourn%d" % t)))
			v.sort()
			rows.append(["%d tentpoles + %d tournaments" % [n, t], _pct(v, 5), _pct(v, 50), _pct(v, 95), _mean(v),
				_sum(v) / lived_years])
	_table(["Density per year", "p5 per life", "p50", "p95", "mean", "per lived year"], rows)


func _section_hints(daily: Array) -> void:
	_md.append("## Experiment 5: hint lead time\n")
	var rows := []
	for k in HINT_LEADS:
		var p := "hint%d_" % k
		rows.append(["%d days" % k,
			_mean(_vals(daily, p + "shows")), _pct(_vals(daily, p + "shows"), 50),
			_mean(_vals(daily, p + "ples")),
			_mean(_vals(daily, p + "tent2")), _share(daily, func(r): return r[p + "tent2"] != "0"),
			_mean(_vals(daily, p + "tent4")), _share(daily, func(r): return r[p + "tent4"] != "0"),
			_share(daily, func(r): return r[p + "after_prime"] == "1"),
			_share(daily, func(r): return r[p + "ple_week"] == "1"),
			_share(daily, func(r): return r[p + "tent2_week"] == "1"),
			_share(daily, func(r): return r[p + "tent4_week"] == "1")])
	_table(["Lead K", "shows after hint, mean", "p50", "PLEs after, mean", "tentpoles after (2/yr), mean", ">= 1 tentpole after (2/yr), %",
		"tentpoles after (4/yr), mean", ">= 1 (4/yr), %", "hint after retire unlock, %", "hint in a PLE week, %",
		"hint in a tentpole week (2/yr), %", "(4/yr), %"], rows)


func _section_peaks(daily: Array) -> void:
	_md.append("## Experiment 6: peak window vs tentpoles\n")
	_md.append("Share of lives whose peak window (point peak +/- %d days, or the plateau) contains a tentpole. Cells marked * fall in the %d-%d%% band.\n" % [
		PEAK_HALF_WINDOW, BAND[0], BAND[1]])
	var rows := []
	for dist in LIFESPANS:
		for shape in PEAK_SHAPES:
			var row := ["%s lifespan, %s peak" % [dist, shape]]
			for n in PEAK_DENSITIES:
				var s := _share(daily, func(r): return r["peak_%s_%s_n%d" % [shape, dist, n]] == "1")
				row.append(_g(s) + (" *" if s >= BAND[0] and s <= BAND[1] else ""))
			row.append(_share(daily, func(r): return r["peak_no_evolution_" + dist] == "1") if shape == "evolution" else "-")
			rows.append(row)
	_table(["Combination", "2 tentpoles/yr, %", "4 tentpoles/yr, %", "no evolution inside lifespan (falls back to fraction), %"], rows)
	var lens := []
	for dist in LIFESPANS:
		var v := _vals(daily, "life_len_" + dist)
		lens.append([dist, _pct(v, 5), _pct(v, 50), _pct(v, 95)])
	_table(["Lifespan distribution", "p5 days", "p50", "p95"], lens)
	_md.append("Long lifespans: %s%% of lives had not reached Legend by their simulated death, so their evolution age past it is unknown (treated as no Legend).\n" % _g(
		_share(daily, func(r): return r["censored_long"] == "1")))


func _section_titles(daily: Array, years: Array) -> void:
	_md.append("## Experiment 7: titles\n")
	_md.append(("A PLE cycle ends at each PLE. Eligible: the wrestler's card position, or a midcard title, makes them eligible for a title at that PLE. " +
		"Busy: they worked at least %d of the cycle's 8 episodes. In the title picture: in a No. 1 Contender's match, or the contender outright. " +
		"Operator target: a title shot every 2 to 3 busy eligible cycles. Titles.CONTENDER_MIN_WINS = %d.\n") % [BUSY_EPISODES, Titles.CONTENDER_MIN_WINS])
	var total := func(key: String) -> float: return _sum(_vals(daily, key))
	var cycles: float = total.call("ple_cycles")
	var elig: float = total.call("elig_cycles")
	var busy: float = total.call("busy_cycles")
	var shots: float = total.call("elig_shots")
	var title_cycles := _sum(_vals(years, "ple")) * Titles.KINDS.size() * RosterManager.SHOWS.size()
	_table(["Metric", "value"], [
		["PLE cycles lived", cycles],
		["Eligible cycles, % of cycles", 100.0 * elig / cycles],
		["Busy eligible cycles, % of eligible", 100.0 * busy / elig],
		["Busy eligible cycles in the title picture, %", 100.0 * total.call("busy_picture") / busy],
		["  of those, the only qualifier (contender outright), %", 100.0 * total.call("busy_outright") / total.call("busy_picture")],
		["  of the rest, No. 1 Contender's matches won (one not worked counts as lost), %", 100.0 * (total.call("busy_shots") - total.call("busy_outright")) / (total.call("busy_picture") - total.call("busy_outright"))],
		["Title shots per busy eligible cycle", "%.3f" % (total.call("busy_shots") / busy)],
		["  one title shot every N busy eligible cycles", "%.2f" % (busy / total.call("busy_shots"))],
		["Title shots per eligible cycle, any workload", "%.3f" % (shots / elig)],
		["Title shots worked (PLE worked), %", 100.0 * total.call("shots_worked") / shots],
		["Title wins per life, mean", "%.2f" % _mean(_vals(daily, "title_wins"))],
		["Lives that won a title, %", _share(daily, func(r): return r["title_wins"] != "0")],
		["Title defenses as champion per life, mean", "%.2f" % _mean(_vals(daily, "champion_defenses"))],
		["Episode title matches per title per PLE cycle", "%.3f" % (_sum(_vals(years, "episode_title_matches")) / title_cycles)],
		["PLE title matches per title per PLE", "%.3f" % (_sum(_vals(years, "ple_title_matches")) / title_cycles)],
	])


# Experiment 7's sweep: the daily policy rerun with Titles.CONTENDER_MIN_WINS
# set to each value (tags titles_w<N>, written by run_calendar_experiments.sh).
func _section_title_sweep(dir: String) -> void:
	var re := RegEx.create_from_string("^titles_w(\\d+)_s\\d+\\.csv$")
	var wins := {}
	for name in DirAccess.get_files_at(dir):
		var m := re.search(name)
		if m != null:
			wins[int(m.get_string(1))] = true
	if wins.is_empty():
		return
	_md.append("### Win requirement sweep\n")
	var keys := wins.keys()
	keys.sort()
	var rows := []
	for n in keys:
		var rs := _load_tag(dir, "titles_w%d" % n)
		var busy := _sum(_vals(rs, "busy_cycles"))
		var shots := _sum(_vals(rs, "busy_shots"))
		rows.append(["%d%s" % [n, " (current)" if n == Titles.CONTENDER_MIN_WINS else ""], float(rs.size()), busy,
			100.0 * _sum(_vals(rs, "busy_picture")) / busy, "%.3f" % (shots / busy), "%.2f" % (busy / shots)])
	_table(["Wins to qualify", "lives", "busy eligible cycles", "in the title picture, %", "title shots per busy eligible cycle", "one every N cycles"], rows)


# Per-life rows split in two files to keep each under ~1 MB: the life itself,
# and the experiment 5 and 6 columns (keyed by game_seed and life).
const CALENDAR_PREFIXES := ["hint", "peak_", "life_len_", "censored_", "game_hint_lead"]

func _write_split(base: String, rows: Array[Dictionary]) -> void:
	var life_rows := []
	var cal_rows := []
	for r in rows:
		var life := {}
		var cal := {"game_seed": r["game_seed"], "life": r["life"]}
		for k in r:
			var is_cal := CALENDAR_PREFIXES.any(func(p): return k.begins_with(p))
			if is_cal:
				cal[k] = r[k]
			else:
				life[k] = r[k]
		life_rows.append(life)
		cal_rows.append(cal)
	_write_csv(base + ".csv", life_rows)
	_write_csv(base + "_calendar.csv", cal_rows)
