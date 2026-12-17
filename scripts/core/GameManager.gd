extends Node
class_name GameManager

# ---------------------------------------------------------------------------
# GameManager — central game state autoload (GM).
#
# SINGLE SOURCE OF TRUTH FOR TIME:
#   advance_day() — the ONE function that advances both the world
#   calendar and the wrestler's lifespan. Called exactly once per in-game day
#   by either CalendarSystem (player) or CareerSimulator (sim). Nothing else
#   should ever call advance_day() or wrestler.age_one_day() directly.
#
# Every timed mechanic is an entry on schedule (see Scheduler). advance_day()
# resolves the day's entries through _entry_handlers; death, the retire
# unlock and hints all arrive that way.
# ---------------------------------------------------------------------------

const SAVE_VERSION := 1
const SAVE_PATH    := "user://save.json"

var current_wrestler_node: Wrestler

# One seeded generator per save. Every roll on the game path draws from it.
var rng := RandomNumberGenerator.new()

# The only stored time value. 0 = Yr1 Mo1 Wk1 Day1. See GameClock.
var absolute_day: int = 0

var day: int:
	get: return GameClock.day_of_week(absolute_day)
var week: int:
	get: return GameClock.week_of_month(absolute_day)
var month: int:
	get: return GameClock.month(absolute_day)
var year: int:
	get: return GameClock.year(absolute_day)

# Coach queue — index 0 = primary, index 1 = secondary
var coaches: Array[CoachResource] = []

# Hall of Fame — all voluntarily retired wrestlers
var hall_of_fame: Array[CoachResource] = []

var schedule := Scheduler.new()

# Set when the wrestler's prime_turn entry fires.
var retire_option_unlocked: bool = false

# Resolution order for one day. Each name is a method on this node. Kept by
# experiment 3 (docs/experiments/calendar-experiments.md): moving the clock
# tick or the aging step breaks the lifespan countdown, and moving the week
# boundary ahead of entries hands it to a monster that dies that day.
# Nothing else assumes the order.
var day_steps: Array[StringName] = [
	&"_age_monster",
	&"_tick_clock",
	&"_resolve_todays_entries",
	&"_tick_coaches",
	&"_tick_roster",
	&"_check_evolution",
	&"_week_boundary",
]

# kind -> handler(entry). A kind with no handler (tv, ple,
# season_start) only emits entry_fired.
var _entry_handlers: Dictionary = {
	"lifespan_end": _on_lifespan_end,
	"growth_gate":  _on_growth_gate,
	"prime_turn":   _on_prime_turn,
	"hint":         _on_hint,
	"tour":         _on_tour_day,
}

var _died_today: bool = false

# ---------------------------------------------------------------------------
# Player contract state
# Empty strings mean the player is unsigned (indie / working the circuit).
# ---------------------------------------------------------------------------
var contracted_promotion_id: String = ""   # id of signed promotion, or ""
var contract_shows_attended: int    = 0    # shows attended under current contract

# ---------------------------------------------------------------------------
# Player relationship registry
# Keyed by NPC id. Value is a RelationshipRecord.
# All relationship reads/writes for the player wrestler go through GM
# so they persist across wrestler deaths and retirements.
# ---------------------------------------------------------------------------
var player_relationships: Dictionary = {}  # npc_id -> RelationshipRecord


signal day_advanced(day: int, week: int, month: int, year: int)
signal wrestler_changed(wrestler: Wrestler)
signal evolution_triggered(wrestler: Wrestler, new_stage: String)
signal coach_died(coach: CoachResource, slot: int)
signal coach_assigned(coach: CoachResource, slot: int)
signal wrestler_retired(wrestler: Wrestler, coach: CoachResource)
signal wrestler_died(wrestler: Wrestler)
signal retire_available()
signal week_started(wrestler: Wrestler)
signal contract_offered(promotion: PromotionResource)
signal contract_signed(promotion: PromotionResource)
signal contract_released(promotion_id: String)
signal entry_fired(entry: ScheduledEntry)
signal hint_shown(channel: String, text: String)
signal lifespan_revealed(wrestler: Wrestler, source: String)
signal tour_completed(tour_id: String, move: String)


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

func _init() -> void:
	for kind in ScheduleWriters.SURPRISE_HEADLINES:
		_entry_handlers[kind] = _on_surprise


func _ready() -> void:
	new_game(int(Time.get_unix_time_from_system() * 1000.0))


# Resets every piece of game state, then starts a fresh wrestler.
# The same seed always produces the same world and the same run.
func new_game(game_seed: int) -> void:
	rng = RandomNumberGenerator.new()
	rng.seed = game_seed
	absolute_day = 0
	coaches.clear()
	hall_of_fame.clear()
	contracted_promotion_id = ""
	contract_shows_attended = 0
	player_relationships = {}
	retire_option_unlocked = false
	schedule = Scheduler.new()
	RM.reset_world()
	HL.clear()
	# The calendar always holds the current season and the next one. Each
	# season boundary prunes what ended before it (see _on_week_boundary).
	ScheduleWriters.write_season(schedule, RM.get_all_promotions(), 1, rng)
	ScheduleWriters.write_season(schedule, RM.get_all_promotions(), 2, rng)
	_start_new_wrestler()


# ---------------------------------------------------------------------------
# Save / load
# ---------------------------------------------------------------------------

func save_state() -> Dictionary:
	return {
		"version":      SAVE_VERSION,
		"absolute_day": absolute_day,
		# Strings: JSON numbers are doubles and would round a 64-bit state.
		"rng_seed":     str(rng.seed),
		"rng_state":    str(rng.state),
		"schedule":     schedule.to_dict(),
		"wrestler":     SaveCodec.encode(current_wrestler_node.res),
		"hall_of_fame": SaveCodec.encode(hall_of_fame),
		# Every coach is also in the hall of fame. Indices keep them the same objects.
		"coach_indices": coaches.map(func(c: CoachResource): return hall_of_fame.find(c)),
		"retire_option_unlocked":  retire_option_unlocked,
		"contracted_promotion_id": contracted_promotion_id,
		"contract_shows_attended": contract_shows_attended,
		"player_relationships":    SaveCodec.encode(player_relationships),
		"world":     RM.save_state(),
		"headlines": HL.save_state(),
	}


func load_state(d: Dictionary) -> bool:
	if d.get("version") != SAVE_VERSION:
		push_error("GM.load_state: unsupported save version %s" % str(d.get("version")))
		return false
	rng = RandomNumberGenerator.new()
	rng.seed  = String(d["rng_seed"]).to_int()
	rng.state = String(d["rng_state"]).to_int()
	absolute_day = d["absolute_day"]
	schedule = Scheduler.from_dict(d["schedule"])
	hall_of_fame.assign(SaveCodec.decode(d["hall_of_fame"]))
	coaches.assign(d["coach_indices"].map(func(i: int): return hall_of_fame[i]))
	retire_option_unlocked  = d["retire_option_unlocked"]
	contracted_promotion_id = d["contracted_promotion_id"]
	contract_shows_attended = d["contract_shows_attended"]
	player_relationships    = SaveCodec.decode(d["player_relationships"])
	RM.load_state(d["world"])
	HL.load_state(d["headlines"])
	_load_wrestler_from_resource(SaveCodec.decode(d["wrestler"]))
	return true


func save_to_file(path: String = SAVE_PATH) -> Error:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(SaveCodec.to_json(save_state()))
	return OK


func load_from_file(path: String = SAVE_PATH) -> bool:
	if not FileAccess.file_exists(path):
		return false
	var data = SaveCodec.from_json(FileAccess.get_file_as_string(path))
	return data is Dictionary and load_state(data)


# Validates and books an entry (a tour) against the player's contract.
# Returns Scheduler.book's {"blocked", "warnings"}; an empty "blocked" means it is on the calendar.
func book(e: ScheduledEntry) -> Dictionary:
	return schedule.book(e, {"contracted_promotion_id": contracted_promotion_id})


# Books a Tours.TABLE tour starting tomorrow: today's entries have already resolved.
func book_tour(tour_id: String) -> Dictionary:
	return book(Tours.entry(tour_id, absolute_day + 1))


# The tour holding the player today, or null. A held day has no player action.
func tour_today() -> ScheduledEntry:
	for e in schedule.entries_on(absolute_day):
		if e.owner_id == ScheduledEntry.OWNER_PLAYER and e.locks():
			return e
	return null


# Seeded Fisher-Yates; Array.shuffle() would use the global generator.
func rng_shuffle(arr: Array) -> void:
	for i in range(arr.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp = arr[i]
		arr[i] = arr[j]
		arr[j] = tmp


# ---------------------------------------------------------------------------
# THE single day-advance function.
# Runs day_steps in order. Returns true if the wrestler died this day; a
# replacement wrestler is already in place when it returns.
# ---------------------------------------------------------------------------

func advance_day() -> bool:
	if current_wrestler_node == null:
		return false
	_died_today = false
	for step in day_steps:
		call(step)
	emit_signal("day_advanced", day, week, month, year)
	return _died_today


func _age_monster() -> void:
	current_wrestler_node.age_one_day()


func _tick_clock() -> void:
	absolute_day += 1


func _resolve_todays_entries() -> void:
	if ScheduleWriters.SURPRISE_MODE == ScheduleWriters.SurpriseMode.ROLL_ON_DAY:
		ScheduleWriters.roll_surprise(schedule, absolute_day, rng)
	for e in schedule.entries_on(absolute_day):
		# An earlier entry today (a death) may have cancelled this one.
		if not schedule.has(e.id):
			continue
		var handler: Callable = _entry_handlers.get(e.kind, Callable())
		if handler.is_valid():
			handler.call(e)
		emit_signal("entry_fired", e)


func _tick_roster() -> void:
	RM.tick_day()


func _week_boundary() -> void:
	if day != 1:
		return
	emit_signal("week_started", current_wrestler_node)
	_on_week_boundary()


func _on_week_boundary() -> void:
	RM.tick_week()

	# Decay player relationships
	_tick_player_relationships()

	# Check for contract offer eligibility
	_check_contract_offer()

	if absolute_day % GameClock.DAYS_PER_YEAR == 0:
		schedule.prune_before(absolute_day)
		ScheduleWriters.write_season(schedule, RM.get_all_promotions(), year + 1, rng)


# ---------------------------------------------------------------------------
# Scheduled entry handlers
# ---------------------------------------------------------------------------

func _on_lifespan_end(_e: ScheduledEntry) -> void:
	_died_today = true
	die_current_wrestler()


func _on_growth_gate(e: ScheduledEntry) -> void:
	current_wrestler_node.record_clock(e.kind)


func _on_prime_turn(e: ScheduledEntry) -> void:
	current_wrestler_node.record_clock(e.kind)
	retire_option_unlocked = true
	emit_signal("retire_available")


# Each text channel draws its line now, so it can name today's coach and promotion.
func _on_hint(e: ScheduledEntry) -> void:
	var intensity: int = e.payload["intensity"]
	for channel: String in e.payload["channels"]:
		if channel == "stat_dip":
			current_wrestler_node.set_decline_stage(intensity)
			continue
		var text := NarrativeLibrary.get_hint(channel, intensity, _hint_params())
		current_wrestler_node.record_hint(absolute_day, channel, text)
		if channel == "press":
			HL._add_entry(text, "hint")
		emit_signal("hint_shown", channel, text)


func _hint_params() -> Dictionary:
	var coach := get_primary_coach()
	var promo := get_contracted_promotion()
	return {
		"a":         current_wrestler_node.get_display_name(),
		"coach":     coach.display_name if coach != null else NarrativeLibrary.HINT_FALLBACK_COACH,
		"promotion": promo.display_name if promo != null else "Indie circuit",
	}


func _on_tour_day(e: ScheduledEntry) -> void:
	var w := current_wrestler_node
	var tour_id: String = e.payload["tour_id"]
	w.add_stats(Tours.daily_delta(w, tour_id))
	if e.last_day() != absolute_day:
		return
	var t: Dictionary = Tours.TABLE[tour_id]
	w.add_to_stat("fame", t["fame"])
	var move := ""
	if t["teaches_move"] and rng.randf() < Tours.tuning["move_chance"]:
		move = Tours.next_move(w)
		if move != "":
			w.res.learned_moves.append(move)
	w.apply_personality_pressure("tour_completed")
	SL.log_event("TOUR COMPLETED — %s%s" % [t["name"], ", learned %s" % move if move != "" else ""])
	emit_signal("tour_completed", tour_id, move)


func _on_surprise(e: ScheduledEntry) -> void:
	HL._add_entry(e.payload.get("headline", ""), "surprise")


# ---------------------------------------------------------------------------
# Lifespan readout — what the player may know of the hidden clock
# ---------------------------------------------------------------------------

# A fuzzy stage of life, built only from clock events that have already
# fired, so it never tells the player more than the hints have.
func life_band() -> String:
	var res := current_wrestler_node.res
	if res.decline_stage >= 3:
		return "Twilight"
	if res.decline_stage >= 1:
		return "Veteran"
	if "prime_turn" in res.clock_fired:
		return "In their prime"
	if "growth_gate" in res.clock_fired:
		return "Rising"
	return "Fresh"


# The band, plus the exact death date once a rare reveal has granted it.
func life_readout() -> String:
	if not current_wrestler_node.res.lifespan_revealed:
		return life_band()
	return "%s (fated to fall on %s)" % [life_band(), GameClock.label(death_day())]


func death_day() -> int:
	return absolute_day + current_wrestler_node.res.lifespan_days


# The rare reveal: an item, a coach or a story beat calls this. Nothing in
# the game calls it yet.
func reveal_exact_lifespan(source: String) -> void:
	if current_wrestler_node.res.lifespan_revealed:
		return
	current_wrestler_node.reveal_lifespan()
	SL.log_event("LIFESPAN REVEALED — %s, by %s: %s" % [
		current_wrestler_node.get_display_name(), source, GameClock.label(death_day())
	])
	emit_signal("lifespan_revealed", current_wrestler_node, source)


# ---------------------------------------------------------------------------
# Player relationship management
# ---------------------------------------------------------------------------

# Returns the player's relationship record with a given NPC.
# Creates a new Stranger record if none exists.
func get_player_relationship(npc_id: String) -> RelationshipRecord:
	if not player_relationships.has(npc_id):
		var npc: NPCResource = null
		if has_node("/root/RM"):
			var rm: RosterManager = get_node("/root/RM") as RosterManager
			if rm != null:
				npc = rm.get_npc(npc_id)
		var npc_name: String = npc.display_name if npc != null else npc_id
		var rel: RelationshipRecord = RelationshipRecord.create(npc_id, npc_name, absolute_week())
		player_relationships[npc_id] = rel
	return player_relationships[npc_id]


# Records a show interaction between the player and an NPC.
# Called by ShowManager after resolving each show event.
func record_player_interaction(npc_id: String, event_type: String) -> void:
	var rel: RelationshipRecord = get_player_relationship(npc_id)
	rel.record_interaction(event_type, absolute_week())


func _tick_player_relationships() -> void:
	var current_week := absolute_week()
	for rel in player_relationships.values():
		rel.tick_decay(current_week)


# Returns all player relationships sorted by intensity descending.
func get_player_relationships_sorted() -> Array:
	var rels := player_relationships.values()
	rels.sort_custom(func(a: RelationshipRecord, b: RelationshipRecord):
		return a.intensity > b.intensity
	)
	return rels


# Returns player relationships of a specific type.
func get_player_relationships_of_type(type: String) -> Array:
	return player_relationships.values().filter(
		func(r: RelationshipRecord): return r.type == type
	)


# ---------------------------------------------------------------------------
# Contract management
# ---------------------------------------------------------------------------

func sign_contract(promotion_id: String) -> void:
	contracted_promotion_id = promotion_id
	contract_shows_attended = 0
	var promo := _get_rm_promotion(promotion_id)
	if promo != null:
		emit_signal("contract_signed", promo)
		SL.log_event("CONTRACT SIGNED — %s" % promo.display_name)


func release_contract() -> void:
	var old_id := contracted_promotion_id
	contracted_promotion_id = ""
	contract_shows_attended = 0
	emit_signal("contract_released", old_id)


func is_contracted() -> bool:
	return contracted_promotion_id != ""


func get_contracted_promotion() -> PromotionResource:
	return _get_rm_promotion(contracted_promotion_id)


# ---------------------------------------------------------------------------
# Contract offer logic
# Called weekly. Checks if the player has earned a contract offer.
# Phase 1: one offer threshold per rank based on fame and wins.
# ---------------------------------------------------------------------------

func _check_contract_offer() -> void:
	# Already contracted — no new offers
	if is_contracted():
		return

	var wrestler: Wrestler = current_wrestler_node
	if wrestler == null:
		return

	var fame  := int(wrestler.get_stat("fame"))
	var rank  := _get_player_rank()

	# Fame threshold to attract a contract offer, per rank
	# These are low for Phase 1 — tune during playtesting
	var fame_threshold := _contract_fame_threshold(rank)
	if fame < fame_threshold:
		return

	# Find the appropriate promotion for the player's rank
	if not has_node("/root/RM"):
		return
	var rm: RosterManager = get_node("/root/RM") as RosterManager
	if rm == null:
		return

	var promo := rm.get_promotion_for_rank(rank)
	if promo == null:
		return

	# Don't offer repeatedly — check if we've offered this one recently
	# Phase 2 will track offer history; for now just emit once per fame threshold
	emit_signal("contract_offered", promo)
	SL.log_event("CONTRACT OFFER — %s (Fame: %d)" % [promo.display_name, fame])


func _contract_fame_threshold(rank: String) -> int:
	match rank:
		"E": return 15
		"D": return 30
		"C": return 45
		"B": return 60
		"A": return 75
		"S": return 90
	return 999


# Returns the player's current competitive rank based on fame.
# Phase 2 will use a more nuanced rank system tied to contracts and wins.
func _get_player_rank() -> String:
	var wrestler: Wrestler = current_wrestler_node
	if wrestler == null:
		return "E"
	var fame := int(wrestler.get_stat("fame"))
	if fame >= 85: return "S"
	if fame >= 70: return "A"
	if fame >= 55: return "B"
	if fame >= 40: return "C"
	if fame >= 20: return "D"
	return "E"


# Public accessor used by ShowManager and UI
func get_player_rank() -> String:
	return _get_player_rank()


# ---------------------------------------------------------------------------
# Wrestler creation
# ---------------------------------------------------------------------------

func _start_new_wrestler() -> void:
	# The retire option opens at this fraction of the lifespan (prime_turn).
	var prime_fraction := rng.randf_range(0.45, 0.55)
	retire_option_unlocked = false

	var rookies: Array = SR.get_all_species().filter(
		func(s: WrestlerSpeciesResource): return s.stage == "Rookie"
	)
	var valid_rookies: Array = rookies.filter(func(s: WrestlerSpeciesResource):
		return ES.get_line_for_species(s.id) != null
	)

	if not valid_rookies.is_empty():
		var species: WrestlerSpeciesResource = valid_rookies[rng.randi() % valid_rookies.size()]
		var wr := create_wrestler_from_species(species)
		_load_wrestler_from_resource(wr)
		_write_monster_clock(prime_fraction)
		return

	push_warning("GameManager: no valid rookie species found with a complete evolution line")
	var default_wr          := WrestlerResource.new()
	default_wr.display_name = "Unknown"
	default_wr.stage        = "Rookie"
	default_wr.lifespan_days = 1825
	_load_wrestler_from_resource(default_wr)
	_write_monster_clock(prime_fraction)


func _write_monster_clock(prime_fraction: float) -> void:
	var res := current_wrestler_node.res
	ScheduleWriters.write_monster_clock(
		schedule, absolute_day, res.lifespan_days, _growth_gate_age(res.species), prime_fraction
	)


# The AGE_MIN of the line's rookie_to_pro conditions, or 0 if it has none.
func _growth_gate_age(species: WrestlerSpeciesResource) -> int:
	if species == null:
		return 0
	var line := ES.get_line_for_species(species.id)
	if line == null:
		return 0
	for c in line.conditions_rookie_to_pro:
		if c.type == EvolutionCondition.Type.AGE_MIN:
			return c.days
	return 0


func create_wrestler_from_species(species: WrestlerSpeciesResource) -> WrestlerResource:
	var wr         := WrestlerResource.new()
	wr.species      = species
	wr.stage        = "Rookie"
	wr.display_name = species.display_name

	for key in StatDefs.CORE:
		var base: int = species.base_stats.get(key, 40)
		wr.set(key, base + rng.randi_range(-5, 5))

	wr.lifespan_days = _roll_lifespan(species)

	var all_personalities := PersonalityDefs.all_ids()
	var eligible := all_personalities.filter(func(p): return p != "legendary")
	wr.personality = eligible[rng.randi() % eligible.size()]

	wr.training_session_counts = {}
	wr.personality_pressure    = {}
	wr.events_triggered        = []
	wr.items_consumed          = []
	wr.championships_held      = []

	return wr


func _roll_lifespan(species: WrestlerSpeciesResource) -> int:
	var roll := rng.randi_range(-species.lifespan_variance, species.lifespan_variance)
	return max(species.lifespan_min, species.lifespan_base + roll)


func _load_wrestler_from_resource(res: WrestlerResource) -> void:
	if is_instance_valid(current_wrestler_node):
		current_wrestler_node.queue_free()
	current_wrestler_node = Wrestler.new()
	current_wrestler_node.apply_resource(res)
	emit_signal("wrestler_changed", current_wrestler_node)


# ---------------------------------------------------------------------------
# Retirement
# ---------------------------------------------------------------------------

func voluntary_retire() -> void:
	if current_wrestler_node == null:
		return

	var coach := CoachResource.from_wrestler(current_wrestler_node)
	add_to_hall_of_fame(coach)
	_assign_coach_to_queue(coach)

	SL.log_event("RETIRED — %s | Stage: %s | Coach bonus: %s +%d | Days remaining: %d" % [
		current_wrestler_node.get_display_name(),
		current_wrestler_node.get_stage(),
		coach.bonus_stat, coach.bonus_value,
		coach.days_remaining,
	])

	emit_signal("wrestler_retired", current_wrestler_node, coach)
	release_contract()
	_cancel_player_bookings()
	_start_new_wrestler()


func die_current_wrestler() -> void:
	if current_wrestler_node == null:
		return

	SL.log_event("DIED — %s | Stage: %s | No coach created" % [
		current_wrestler_node.get_display_name(),
		current_wrestler_node.get_stage(),
	])

	emit_signal("wrestler_died", current_wrestler_node)
	release_contract()
	_cancel_player_bookings()
	_start_new_wrestler()


# Today's entries have already resolved, so only later days are cancelled.
func _cancel_player_bookings() -> void:
	for e in schedule.cancel_owner_from(ScheduledEntry.OWNER_PLAYER, absolute_day + 1):
		SL.log_event("CANCELLED — %s on %s" % [e.kind, GameClock.label(e.absolute_day)])


# ---------------------------------------------------------------------------
# Coach queue
# ---------------------------------------------------------------------------

func _assign_coach_to_queue(coach: CoachResource) -> void:
	if coaches.size() < 2:
		coaches.append(coach)
		emit_signal("coach_assigned", coach, coaches.size() - 1)
	else:
		coaches[1] = coach
		emit_signal("coach_assigned", coach, 1)


func get_primary_coach() -> CoachResource:
	return coaches[0] if coaches.size() > 0 else null


func get_secondary_coach() -> CoachResource:
	return coaches[1] if coaches.size() > 1 else null


func get_active_coaches() -> Array[CoachResource]:
	return coaches.duplicate()


func _promote_coaches() -> void:
	var alive: Array[CoachResource] = []
	for c in coaches:
		if c != null:
			alive.append(c)
	coaches = alive


func _tick_coaches() -> void:
	var died_indices: Array[int] = []
	for i in range(coaches.size()):
		coaches[i].days_remaining -= 1
		if coaches[i].days_remaining <= 0:
			died_indices.append(i)
	for i in died_indices:
		emit_signal("coach_died", coaches[i], i)
		coaches[i] = null
	if not died_indices.is_empty():
		_promote_coaches()


# ---------------------------------------------------------------------------
# Hall of Fame
# ---------------------------------------------------------------------------

func add_to_hall_of_fame(coach: CoachResource) -> void:
	hall_of_fame.append(coach)


# ---------------------------------------------------------------------------
# Evolution check
# ---------------------------------------------------------------------------

func _check_evolution() -> void:
	if current_wrestler_node == null:
		return
	var new_stage := ES.check_evolution(current_wrestler_node)
	if new_stage != "":
		emit_signal("evolution_triggered", current_wrestler_node, new_stage)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

func _get_rm_promotion(promo_id: String) -> PromotionResource:
	if promo_id == "" or not has_node("/root/RM"):
		return null
	var rm: RosterManager = get_node("/root/RM") as RosterManager
	if rm == null:
		return null
	return rm.get_promotion(promo_id)


func absolute_week() -> int:
	return GameClock.absolute_week(absolute_day)


# ---------------------------------------------------------------------------
# Legacy shim — CalendarSystem used to call this
# ---------------------------------------------------------------------------

func retire_current_wrestler() -> void:
	die_current_wrestler()
