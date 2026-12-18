extends Node
class_name Wrestler

# ---------------------------------------------------------------------------
# Wrestler is the behavioral layer over WrestlerResource.
# It owns all stat mutation, career tracking, and personality logic.
#
# Rules:
#   - No other system reads or writes WrestlerResource fields directly.
#   - All stat changes go through add_to_stat() or add_stats().
#   - All career events go through the record_* / trigger_* methods below.
#   - UI code only calls get_stat() and the read helpers — never res.field.
# ---------------------------------------------------------------------------

var res: WrestlerResource


# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------

func apply_resource(r: WrestlerResource) -> void:
	# Duplicate so we never mutate the source template
	res = r.duplicate(true)


# ---------------------------------------------------------------------------
# Stat reading
# ---------------------------------------------------------------------------

func get_stat(key: String) -> float:
	if res == null:
		return 0.0
	if key in StatDefs.ALL:
		var v = res.get(key)
		return float(v) if v != null else 0.0
	push_warning("Wrestler.get_stat: unknown key '%s'" % key)
	return 0.0


# ---------------------------------------------------------------------------
# Stat writing — all mutations go through these three methods
# ---------------------------------------------------------------------------

# Set a stat to an absolute value.
# Use for: initialisation, evolution overrides, loading from save.
func set_stat_absolute(key: String, value) -> void:
	if res == null:
		return
	if not key in StatDefs.ALL:
		push_warning("Wrestler.set_stat_absolute: unknown key '%s'" % key)
		return
	res.set(key, StatDefs.clamp_value(key, float(value)))


# Add a delta to a stat.
# Use for: training results, match rewards, injury penalties, item effects.
func add_to_stat(key: String, delta) -> void:
	if res == null:
		return
	if not key in StatDefs.ALL:
		push_warning("Wrestler.add_to_stat: unknown key '%s'" % key)
		return
	var current := get_stat(key)
	res.set(key, StatDefs.clamp_value(key, current + float(delta)))


# Batch stat update.
# Use for: training deltas, match outcomes, evolution bonuses.
# e.g. add_stats({"power": 5, "fatigue": 10, "morale": -5})
func add_stats(delta: Dictionary) -> void:
	if res == null:
		return
	for key in delta.keys():
		add_to_stat(key, delta[key])


# ---------------------------------------------------------------------------
# Growth multiplier
# Applied by TrainingSystem to scale raw training gains.
# Combines species growth profile, active effects, and soft cap taper.
# ---------------------------------------------------------------------------

func get_growth_multiplier(stat: String) -> float:
	if res == null:
		return 1.0

	var base: float = 1.0

	# Species growth profile for this form
	if res.species != null and res.species.growth_profile.has(stat):
		var profile_val: float = float(res.species.growth_profile[stat])
		base *= profile_val

	# Active effect multipliers
	for effect in res.active_effects:
		if effect.growth_multipliers.has(stat):
			var effect_val: float = float(effect.growth_multipliers[stat])
			base *= effect_val

	# Personality modifier
	var personality_mod: int = PersonalityDefs.get_modifier(res.personality, stat)
	base *= (1.0 + personality_mod * 0.2)

	# Soft cap taper
	if res.species != null and res.species.soft_caps.has(stat):
		var cap: float = float(res.species.soft_caps[stat])
		var current: float = get_stat(stat)
		if current > cap:
			var over: float = current - cap
			var taper_range: float = 999.0 - cap
			if taper_range > 0.0:
				var taper: float = 1.0 - (over / taper_range) * 0.9
				base *= max(taper, 0.1)

	return base


# ---------------------------------------------------------------------------
# Training efficiency
# Combined fatigue and morale factor applied to all training gains.
# Both stats are now 0–100.
#   fatigue: 0 = full efficiency, 100 = 30% efficiency
#   morale:  0 = 80% efficiency,  100 = 120% efficiency
# ---------------------------------------------------------------------------

func get_training_efficiency() -> float:
	var fatigue: float = clamp(get_stat("fatigue"), 0.0, 100.0)
	var morale: float  = clamp(get_stat("morale"),  0.0, 100.0)

	var fatigue_factor: float = lerp(1.0, 0.3, fatigue / 100.0)
	var morale_factor: float  = lerp(0.8, 1.2, morale  / 100.0)

	return fatigue_factor * morale_factor * _decline()["training"]


# ---------------------------------------------------------------------------
# Decline — the last months before a hidden death. A stat_dip hint sets the
# stage; training pays less and rest clears less fatigue. Core stats never drop.
# ---------------------------------------------------------------------------

# Indexed by decline_stage. training scales training efficiency; recovery
# scales the fatigue a rest clears.
const DECLINE := [
	{"training": 1.0,  "recovery": 1.0},
	{"training": 0.95, "recovery": 0.9},
	{"training": 0.88, "recovery": 0.8},
	{"training": 0.8,  "recovery": 0.7},
	{"training": 0.7,  "recovery": 0.6},
	{"training": 0.6,  "recovery": 0.5},
]


func set_decline_stage(stage: int) -> void:
	if res != null:
		res.decline_stage = stage


func get_fatigue_recovery() -> float:
	return _decline()["recovery"]


func _decline() -> Dictionary:
	return DECLINE[res.decline_stage if res != null else 0]


# ---------------------------------------------------------------------------
# Career tracking
# All game systems call these methods to record what happened this career.
# These feeds EvolutionSystem condition evaluation and CoachResource generation.
# ---------------------------------------------------------------------------

# Call after every training session. Increments the session counter for that
# stat and fires the matching personality pressure event.
func record_training_session(stat: String) -> void:
	if res == null:
		return
	var current: int = res.training_session_counts.get(stat, 0)
	res.training_session_counts[stat] = current + 1
	apply_personality_pressure("train_" + stat)


# Call when a career event fires (championship won, crowd reaction, etc.).
# Appends to events_triggered so EvolutionCondition.EVENT_TRIGGERED can check it.
func trigger_event(event_id: String) -> void:
	if res == null:
		return
	if not event_id in res.events_triggered:
		res.events_triggered.append(event_id)
	apply_personality_pressure(event_id)


# Call when an item is used. Appends to items_consumed.
func use_item(item_id: String, pressure_event: String = "item_food") -> void:
	if res == null:
		return
	res.items_consumed.append(item_id)
	apply_personality_pressure(pressure_event)


# Call when a championship is won. Appends to championships_held and
# triggers the championship_won personality pressure event.
func record_championship(championship_id: String) -> void:
	if res == null:
		return
	if not championship_id in res.championships_held:
		res.championships_held.append(championship_id)
	trigger_event("championship_won")


# Call after each match: the result counts toward the push rule, and a win
# toward a No. 1 Contender's match.
func record_match(won: bool) -> void:
	if won:
		res.wins_since_push += 1
		res.wins_since_ple += 1
	else:
		res.losses_since_push += 1
	trigger_event("show_win" if won else "show_loss")


func record_clock(kind: String) -> void:
	if res != null and not kind in res.clock_fired:
		res.clock_fired.append(kind)


func reveal_lifespan() -> void:
	if res != null:
		res.lifespan_revealed = true


func record_hint(day: int, channel: String, text: String) -> void:
	if res == null:
		return
	res.hints_seen.append({"day": day, "channel": channel, "text": text})


# At INJURY_FATIGUE or more fatigue, each tour day and each match rolls
# injury_chance for an injury (ADR 0003). SEVERE_SHARE of injuries are severe.
# The payoff runner overrides injury_chance (--injury_chance).
const INJURY_FATIGUE := 80
const DEFAULT_INJURY_CHANCE := 0.04
const SEVERE_SHARE := 0.25
const INJURY_REST_DAYS := {"minor": 7, "severe": 28}
static var injury_chance: float = DEFAULT_INJURY_CHANCE


# One injury roll: "" (no injury, or fatigue under INJURY_FATIGUE), "minor" or
# "severe". Draws from rng only at INJURY_FATIGUE or more.
func roll_injury(rng: RandomNumberGenerator) -> String:
	if res == null or get_stat("fatigue") < INJURY_FATIGUE:
		return ""
	var r := rng.randf()
	if r >= injury_chance:
		return ""
	var severity := "severe" if r < injury_chance * SEVERE_SHARE else "minor"
	record_injury(severity)
	return severity


func is_injured() -> bool:
	return injury_days_left() > 0


func injury_days_left() -> int:
	return res.injury_days_left if res != null else 0


# Call when an injury event fires. It forces INJURY_REST_DAYS[severity] rest days.
func record_injury(severity: String = "minor") -> void:
	if res == null:
		return
	res.injury = severity
	res.injury_days_left = INJURY_REST_DAYS[severity]
	res.injuries_sustained += 1
	var pressure_event := "injury_minor" if severity == "minor" else "injury_severe"
	apply_personality_pressure(pressure_event)
	# Stress penalty — severe injuries add more stress than minor ones
	var stress := 0.1 if severity == "minor" else 0.3
	apply_stress(stress)


# Adds to career stress score. Called by overtraining, injuries, overwork.
# Clamped to 0.0–1.0. Higher stress = worse coach quality at retirement.
func apply_stress(amount: float) -> void:
	if res == null:
		return
	res.career_stress_accumulated = clamp(
		res.career_stress_accumulated + amount, 0.0, 1.0
	)


# ---------------------------------------------------------------------------
# Personality system
# ---------------------------------------------------------------------------

# Applies pressure from an event toward related personalities.
# Reads weights from PersonalityDefs.PRESSURE_EVENTS.
# When any bucket crosses SHIFT_THRESHOLD the personality shifts and all
# buckets reset.
func apply_personality_pressure(event_id: String) -> void:
	if res == null:
		return

	var weights := PersonalityDefs.get_pressure(event_id)
	if weights.is_empty():
		return

	# Add weights to buckets
	for pid in weights.keys():
		var current: float = res.personality_pressure.get(pid, 0.0)
		var next := current + float(weights[pid])
		# Buckets don't go below zero — negative weights drain but don't invert
		res.personality_pressure[pid] = max(0.0, next)

	# Check for a shift — iterate PersonalityDefs order for determinism
	for pid in PersonalityDefs.all_ids():
		if pid == res.personality:
			continue
		var pressure: float = res.personality_pressure.get(pid, 0.0)
		if pressure >= PersonalityDefs.SHIFT_THRESHOLD:
			_shift_personality(pid)
			return


# Bypasses accumulation and shifts personality immediately.
# Use for dramatic career moments (career-ending injury, world title win).
func apply_dramatic_flip(flip_event: String) -> void:
	if res == null:
		return
	if PersonalityDefs.DRAMATIC_FLIPS.has(flip_event):
		var target: String = PersonalityDefs.DRAMATIC_FLIPS[flip_event]
		_shift_personality(target)


func _shift_personality(new_personality: String) -> void:
	if not PersonalityDefs.is_valid(new_personality):
		push_warning("Wrestler._shift_personality: invalid personality '%s'" % new_personality)
		return
	res.personality = new_personality
	# Clear all buckets on shift
	res.personality_pressure.clear()


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

# Called once per in-game day by CalendarSystem.
func age_one_day() -> void:
	add_to_stat("days_lived",   1)
	add_to_stat("lifespan_days", -1)
	on_day_passed()


# Called after age_one_day. Ticks down active effect durations and the forced
# rest days of an injury. An injured wrestler is laid up: no action, and no
# fatigue recovery, so an injury never resets a tired wrestler for free.
func on_day_passed() -> void:
	if res == null:
		return

	if is_injured():
		res.injury_days_left -= 1
		if res.injury_days_left == 0:
			res.injury = ""

	var expired: Array[StatEffect] = []
	for effect in res.active_effects:
		if effect.duration_days > 0:
			effect.duration_days -= 1
			if effect.duration_days <= 0:
				expired.append(effect)

	for effect in expired:
		res.active_effects.erase(effect)


# Returns true if this monster's lifespan has run out.
func is_dead() -> bool:
	return get_stat("lifespan_days") <= 0


# ---------------------------------------------------------------------------
# Effect application
# ---------------------------------------------------------------------------

func apply_effect(effect: StatEffect) -> void:
	if res == null:
		return
	# Apply instant deltas immediately
	if not effect.instant_deltas.is_empty():
		add_stats(effect.instant_deltas)
	# Queue ongoing effects for daily tick
	if effect.duration_days != 0:
		res.active_effects.append(effect)


# ---------------------------------------------------------------------------
# Convenience read helpers (used by UI and systems — not for stat math)
# ---------------------------------------------------------------------------

func get_display_name() -> String:
	return res.display_name if res != null else ""

func get_stage() -> String:
	return res.stage if res != null else ""

func get_hints_seen() -> Array:
	return res.hints_seen.duplicate(true) if res != null else []

func get_personality_display() -> String:
	return PersonalityDefs.get_display_name(res.personality) if res != null else ""

func is_alive() -> bool:
	return not is_dead()
