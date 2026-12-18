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

const LIVES := 50
const GOLDEN_DAYS := 2 * GameClock.DAYS_PER_YEAR
const SAVE_DAY := 300
const SCRAMBLE_DAYS := 10
const SAVE_FILE := "user://calendar_test_save.json"
# sha256 of the TRACE_SEED golden trace. A change here is a behavior change:
# update it only when that change is intended.
const GOLDEN_HASH := "d4747100c633317c1ee02a3ad26bcee3801ea19e73d5613893bf31c7180d6126"
const PLE_WEEK_OF_MONTH := 4

var _pass_count: int = 0
var _fail_count: int = 0

var _sim: CareerSimulator
var _fired_today: Array[String] = []
var _countdown_mismatches: int = 0

# Lives run bookkeeping, written by _on_entry_fired.
var _shows_by_week: Dictionary = {}   # "promo_id|absolute_week" -> Array["show_id@dow" | "ple@dow"]
var _hint_fires: Array = []          # [day, intensity] of each hint fired for the current wrestler
var _ples: Dictionary = {}            # "promo_id|year|month" -> PLE payload
var _rounds: Dictionary = {}          # "promo_id|year" -> Array[[day, round, final]]
var _hints_shown: Array = []          # [channel, text] of every hint_shown since the last clear


func _ready() -> void:
	print("\n[Test] ==================== CALENDAR TEST START ====================")

	_sim = CareerSimulator.new()
	add_child(_sim)
	GM.entry_fired.connect(_on_entry_fired)
	GM.hint_shown.connect(func(channel: String, text: String): _hints_shown.append([channel, text]))

	print("\n[Test] --- GameClock ---")
	_test_game_clock()

	print("\n[Test] --- Seeded RNG ---")
	_test_no_global_random()
	_test_same_seed_same_run()

	print("\n[Test] --- Golden seed and save/load ---")
	_test_golden()

	print("\n[Test] --- One promotion, contract from day one, the push ---")
	_test_one_promotion()
	_test_contract_from_day_one()
	_test_matches_count_toward_push()
	_test_player_push()
	_test_after_a_push()
	_test_npc_push()
	_test_gymhub_push()

	print("\n[Test] --- Two shows, opponents by show ---")
	_test_two_shows()
	_test_episodes_per_week()
	_test_opponent_by_show()
	_test_rival_from_other_show()

	print("\n[Test] --- Match odds without card position, the matchup read ---")
	_test_odds_ignore_card_position()
	_test_matchup_read()
	_test_gymhub_matchup_read()
	_test_multi_way_results()

	print("\n[Test] --- Titles ---")
	_test_titles_on_shows()
	_test_contender_field()
	_test_contender_booking()
	_test_qualification()
	_test_challenge_show()
	_test_player_contender_match()
	_test_ple_defenses()
	_test_title_shot()
	_test_champion_fame()

	print("\n[Test] --- Tours: validation and cancellation ---")
	_test_tour_validation()
	_test_cancel_on_death_and_retire()
	_test_prune()
	_test_tour_days()
	_test_tour_interrupted()
	_test_tour_move_roll()
	_test_gymhub_tour()

	print("\n[Test] --- Injury rolls ---")
	_test_injury_tour_roll()
	_test_injury_minor_rest()
	_test_injury_severe_cancels_tour()
	_test_injury_match_roll()

	print("\n[Test] --- Death hints, decline, life band ---")
	_test_hint_channels()
	_test_decline()
	_test_life_band()
	_test_reveal()
	_test_gymhub()

	print("\n[Test] --- %d lives: visibility, hints, show placement ---" % LIVES)
	_test_lives()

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
# Golden seed
# ---------------------------------------------------------------------------

func _test_golden() -> void:
	_countdown_mismatches = 0
	var started_ms := Time.get_ticks_msec()
	var golden := _run_trace(TRACE_SEED, GOLDEN_DAYS)
	var run_ms := Time.get_ticks_msec() - started_ms
	var hash := "\n".join(golden).sha256_text()
	print("[Test] INFO: golden %d-day run took %d ms, hash %s" % [GOLDEN_DAYS, run_ms, hash])
	# Set GOLDEN_TRACE_OUT to a file path to diff the trace across a hash change.
	var out_path := OS.get_environment("GOLDEN_TRACE_OUT")
	if out_path != "":
		FileAccess.open(out_path, FileAccess.WRITE).store_string("\n".join(golden) + "\n")

	_assert(_run_trace(TRACE_SEED, GOLDEN_DAYS) == golden, "two uninterrupted runs give identical %d-day traces" % GOLDEN_DAYS)
	_assert(hash == GOLDEN_HASH, "golden trace hash is unchanged (got %s)" % hash)
	_assert(_run_trace_with_reload(TRACE_SEED, false) == golden,
		"save at day %d, scramble with another seed, load in memory: trace matches" % SAVE_DAY)
	_assert(_run_trace_with_reload(TRACE_SEED, true) == golden,
		"save at day %d to a JSON file, scramble, reload from disk: trace matches" % SAVE_DAY)
	_assert(_countdown_mismatches == 0,
		"lifespan_days equals lifespan_end day minus today on every golden day (%d mismatches)" % _countdown_mismatches)


func _run_trace_with_reload(game_seed: int, through_disk: bool) -> Array[String]:
	GM.new_game(game_seed)
	var trace: Array[String] = [_world_line()]
	for _i in SAVE_DAY:
		trace.append(_play_one_day())

	var snapshot := {}
	if through_disk:
		_assert(GM.save_to_file(SAVE_FILE) == OK, "save file written")
	else:
		snapshot = GM.save_state()

	GM.new_game(OTHER_SEED)
	for _i in SCRAMBLE_DAYS:
		_play_one_day()

	if through_disk:
		_assert(GM.load_from_file(SAVE_FILE), "save file loads")
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_FILE))
	else:
		_assert(GM.load_state(snapshot), "in-memory save loads")

	for _i in GOLDEN_DAYS - SAVE_DAY:
		trace.append(_play_one_day())
	return trace


# ---------------------------------------------------------------------------
# One promotion
# ---------------------------------------------------------------------------

# Every NPC is on the one promotion's card, the same head count at each card
# position, and a version-1 save (six promotions) is refused.
func _test_one_promotion() -> void:
	GM.new_game(TRACE_SEED)
	var promo := RM.promotion()
	var per_position := {}
	var off_card: Array[String] = []
	for npc in RM.get_all_npcs():
		per_position[npc.rank] = per_position.get(npc.rank, 0) + 1
		if npc.promotion_id != promo.id or not promo.has_npc(npc.id):
			off_card.append(npc.id)
	var expected := {}
	for key in CardPosition.ORDER:
		expected[key] = RosterManager.ANCHORS_PER_RANK + RosterManager.CAREER_PER_RANK
	_assert(per_position == expected and off_card.is_empty(),
		"one promotion holds every NPC, %d at each card position %s, none off its card %s" % [
			expected["E"], str(per_position), str(off_card)])
	var v1 := GM.save_state()
	v1["version"] = 1
	_assert(not GM.load_state(v1), "a version-1 save is refused")


# On day one, before any fame, the player works the promotion's episodes and
# a tour over one warns: they are under contract.
func _test_contract_from_day_one() -> void:
	GM.new_game(TRACE_SEED)
	var promo := RM.promotion()
	var episode_day := GM.absolute_day + 1
	while GM.schedule.show_on(episode_day, promo.id) == null:
		episode_day += 1
	var booked := GM.book(_tour(episode_day - 1, 3))
	_assert(booked["blocked"].is_empty() and booked["warnings"] == ["overlaps_booked_shows"],
		"with 0 fame, a tour over the promotion's episode books and warns (overlaps_booked_shows) %s" % str(booked))
	GM.new_game(TRACE_SEED)
	_advance_to(episode_day)
	var show := SM.todays_show()
	_assert(GM.current_wrestler_node.res.fame == 0 and show != null and show.owner_id == promo.id,
		"with 0 fame, the player's show on day %d is the promotion's episode" % episode_day)


# ---------------------------------------------------------------------------
# The push
# ---------------------------------------------------------------------------

# One episode: the player's match and the background match each count once
# toward the record since the last push of everyone in them.
func _test_matches_count_toward_push() -> void:
	GM.new_game(TRACE_SEED)
	while SM.todays_show() == null:
		GM.advance_day()
	var res := GM.current_wrestler_node.res
	var npc_results := func() -> int:
		return RM.get_all_npcs().reduce(func(sum: int, n: NPCResource): return sum + n.wins_since_push + n.losses_since_push, 0)
	var npc_before: int = npc_results.call()
	SM.run_show()
	_assert(res.wins_since_push + res.losses_since_push == 1 and npc_results.call() - npc_before == 3,
		"an episode adds 1 result to the player's record since the push and 3 to NPCs' (%d-%d, NPCs +%d)" % [
			res.wins_since_push, res.losses_since_push, npc_results.call() - npc_before])


# The week boundary pushes the player one position when they have the next
# position's fame, 5 wins and a winning record since the last push.
func _test_player_push() -> void:
	var pushes: Array = []
	var on_push := func(from: String, to: String): pushes.append([from, to])
	GM.player_pushed.connect(on_push)
	for c in [
		[20, 5, 0, "D", "20 fame and 5-0 since the last push: pushed from Opener to Undercard"],
		[19, 5, 0, "E", "19 fame, one short of Undercard's 20: no push"],
		[20, 4, 0, "E", "4-0: not enough wins, no push"],
		[20, 5, 5, "E", "5-5: not a winning record, no push"],
		[60, 6, 7, "E", "6-7: a losing record, no push even with fame to spare"],
	]:
		GM.new_game(TRACE_SEED)
		pushes.clear()
		_set_record(GM.current_wrestler_node.res, c[0], c[1], c[2])
		_advance_to_week_start()
		var want: Array = [["E", c[3]]] if c[3] != "E" else []
		_assert(GM.get_player_rank() == c[3] and pushes == want, "%s (at %s, signals %s)" % [c[4], GM.get_player_rank(), str(pushes)])
	GM.player_pushed.disconnect(on_push)


# A push moves one position and starts a fresh record. Falling fame never
# drops the player, and the position and record survive save/load.
func _test_after_a_push() -> void:
	GM.new_game(TRACE_SEED)
	var res := GM.current_wrestler_node.res
	_set_record(res, 60, 5, 0)
	_advance_to_week_start()
	_assert(GM.get_player_rank() == "D" and res.wins_since_push == 0 and res.losses_since_push == 0,
		"with fame for Upper midcard, a push still moves one position, to Undercard, and clears the record")
	_advance_to_week_start()
	_assert(GM.get_player_rank() == "D", "the next week, with no wins since the push, there is no second push")
	_set_record(res, 60, 5, 0)
	_advance_to_week_start()
	_assert(GM.get_player_rank() == "C", "5 more wins push the player again, to Midcard")
	_set_record(res, 0, 0, 9)
	_advance_to_week_start()
	_assert(GM.get_player_rank() == "C", "0 fame and 0-9 since the push: no drop down the card")
	_set_record(res, 30, 3, 1)
	var loaded := GM.load_state(GM.save_state())
	res = GM.current_wrestler_node.res
	_assert(loaded and [res.card_position, res.wins_since_push, res.losses_since_push] == ["C", 3, 1],
		"card position and the record since the push survive save/load")


# Career NPCs are pushed by the player's rule at the week boundary, and stay
# on the same roster. The records are set on the last day of the week, after its
# episodes, whose matches would change them.
func _test_npc_push() -> void:
	GM.new_game(TRACE_SEED)
	while GM.day != GameClock.DAYS_PER_WEEK:
		GM.advance_day()
	var promo := RM.promotion()
	var openers: Array = RM.get_all_npcs().filter(func(n: NPCResource): return n.rank == "E")
	var careers: Array = openers.filter(func(n: NPCResource): return n.category == "career")
	var anchor: NPCResource = openers.filter(func(n: NPCResource): return n.category == "anchor")[0]
	var cases := [[20, 5, 0], [20, 4, 0], [20, 5, 5], [19, 5, 0]]
	for i in cases.size():
		_set_record(careers[i], cases[i][0], cases[i][1], cases[i][2])
	_set_record(anchor, 20, 5, 0)
	_advance_to_week_start()
	var got: Array = careers.slice(0, cases.size()).map(func(n: NPCResource): return n.rank)
	_assert(got == ["D", "E", "E", "E"],
		"career Openers at 20/5-0, 20/4-0 (not enough wins), 20/5-5 (no winning record), 19/5-0: only the first is pushed %s" % str(got))
	var pushed: NPCResource = careers[0]
	_assert(pushed.promotion_id == promo.id and promo.has_npc(pushed.id) and pushed.wins_since_push == 0,
		"the pushed NPC stays on the promotion's roster and starts a fresh record")
	_assert(anchor.rank == "E", "an anchor holds its card position")


# GymHub announces a push by card position names, and its contract bar
# follows the player's card position.
func _test_gymhub_push() -> void:
	GM.new_game(TRACE_SEED)
	var hub: Control = load("res://scenes/GymHub.tscn").instantiate()
	add_child(hub)
	var contract: Label = hub.get_node("ContractBar/ContractLabel")
	var before := contract.text
	_set_record(GM.current_wrestler_node.res, 20, 5, 0)
	_advance_to_week_start()
	var dialog: AcceptDialog = hub.get_child(hub.get_child_count() - 1)
	var text := dialog.dialog_text
	dialog.free()
	_assert(text.contains("from Opener to Undercard"),
		"GymHub announces the push: %s" % text)
	_assert(before.ends_with("| Opener") and contract.text.ends_with("| Undercard"),
		"the contract bar names the card position (%s -> %s)" % [before, contract.text])
	remove_child(hub)
	hub.free()


# ---------------------------------------------------------------------------
# Two shows
# ---------------------------------------------------------------------------

# The promotion runs two shows. Every NPC is on exactly one home cast, and
# each show has the same cast at every card position. A dead anchor's
# replacement joins the same home show. The shows survive save/load.
func _test_two_shows() -> void:
	GM.new_game(TRACE_SEED)
	var promo := RM.promotion()
	var shows := promo.shows
	var per_show := RosterManager.ANCHORS_PER_RANK / shows.size()
	var bad: Array[String] = []
	for show in shows:
		for key in CardPosition.ORDER:
			var cast := RM.get_cast(show, key)
			var anchors := cast.filter(func(n: NPCResource): return n.category == "anchor").size()
			if cast.size() != (RosterManager.ANCHORS_PER_RANK + RosterManager.CAREER_PER_RANK) / shows.size() or anchors != per_show:
				bad.append("%s %s: %d (%d anchors)" % [show.id, key, cast.size(), anchors])
	var homeless := RM.get_all_npcs().filter(func(n: NPCResource):
		return shows.filter(func(s: ShowResource): return n.id in s.cast_ids).size() != 1)
	_assert(shows.size() == 2 and bad.is_empty() and homeless.is_empty(),
		"2 shows, each with 1 anchor and 2 career NPCs at every card position %s, every NPC on one home cast (%d not)" % [
			str(bad), homeless.size()])

	var dead: NPCResource = RM.get_anchors_for_rank("C")[1]
	var home := promo.home_show(dead.id)
	dead.lifespan_days = 1
	RM.tick_day()
	var replacement: NPCResource = RM.get_anchors_for_rank("C")[1]
	_assert(replacement.id != dead.id and promo.home_show(replacement.id) == home and not (dead.id in home.cast_ids),
		"a dead anchor leaves %s's cast and its replacement joins it" % home.display_name)

	GM.load_state(GM.save_state())
	var loaded := RM.promotion().shows.map(func(s: ShowResource): return [s.id, s.weekday, s.cast_ids.size()])
	var before := shows.map(func(s: ShowResource): return [s.id, s.weekday, s.cast_ids.size()])
	_assert(loaded == before, "the shows and their casts survive save/load %s" % str(loaded))


# Each week of the calendar holds one TV episode per show, on the show's
# weekday, carrying its id and name.
func _test_episodes_per_week() -> void:
	GM.new_game(TRACE_SEED)
	var promo := RM.promotion()
	var want: Array = promo.shows.map(func(s: ShowResource): return [s.weekday, s.id, s.display_name])
	var bad: Array[String] = []
	for wk in 8:
		var got: Array = []
		for day in range(wk * GameClock.DAYS_PER_WEEK, (wk + 1) * GameClock.DAYS_PER_WEEK):
			var e := GM.schedule.show_on(day, promo.id)
			if e != null and e.layer == ScheduledEntry.Layer.TV:
				got.append([GameClock.day_of_week(day), e.payload["show_id"], e.payload["show_name"]])
		if got != want:
			bad.append("wk%d %s" % [wk + 1, str(got)])
	_assert(bad.is_empty(), "8 weeks: one episode per show per week %s %s" % [str(want), str(bad)])


# On an episode the opponent comes from that show's cast at the player's card
# position, for both shows, at two card positions and over several seeds.
func _test_opponent_by_show() -> void:
	var bad: Array[String] = []
	for game_seed in [TRACE_SEED, 1, 2, 3]:
		for position in ["E", "C"]:
			for show_index in 2:
				GM.new_game(game_seed)
				GM.current_wrestler_node.res.card_position = position
				var show: ShowResource = RM.promotion().shows[show_index]
				while SM.todays_show() == null or SM.todays_show().payload.get("show_id") != show.id:
					GM.advance_day()
				SM.run_show()
				var opponent := RM.get_npc(GM.player_relationships.keys()[0])
				if not (opponent.id in show.cast_ids and opponent.rank == position):
					bad.append("seed %d %s %s: %s on %s at %s" % [
						game_seed, show.id, position, opponent.id, RM.promotion().home_show(opponent.id).id, opponent.rank])
	_assert(bad.is_empty(), "16 episodes: the opponent is on the worked show's cast at the player's card position %s" % str(bad))


# A rival from the other show's cast comes first at the player's card
# position, and at another position joins the draw from the worked show's cast.
func _test_rival_from_other_show() -> void:
	var faced := func(game_seed: int, rival_position: String) -> bool:
		GM.new_game(game_seed)
		var shows := RM.promotion().shows
		while SM.todays_show() == null or SM.todays_show().payload.get("show_id") != shows[0].id:
			GM.advance_day()
		var rival: NPCResource = RM.get_cast(shows[1], rival_position)[0]
		GM.get_player_relationship(rival.id).type = RelationshipRecord.TYPE_RIVAL
		var before := rival.wins + rival.losses
		SM.run_show()
		return rival.wins + rival.losses == before + 1
	var seeds := range(1, 13)
	var same := seeds.filter(func(s: int): return faced.call(s, "E")).size()
	var above := seeds.filter(func(s: int): return faced.call(s, "A")).size()
	_assert(same == seeds.size(),
		"12 episodes: an Opener faces their Opener rival from the other show every time (%d)" % same)
	_assert(above > 0 and above < seeds.size(),
		"12 episodes: a Main event rival from the other show is drawn some of the time, not every time (%d)" % above)


# ---------------------------------------------------------------------------
# Match odds and the matchup read
# ---------------------------------------------------------------------------

# Over 20 episodes, the player against an opponent with an equal combat
# score: moving the opponent from Opener to Headliner changes nothing about
# the match, and equal scores win about half the time.
func _test_odds_ignore_card_position() -> void:
	var differ: Array[String] = []
	var wins := 0
	for game_seed in range(1, 21):
		GM.new_game(game_seed)
		while SM.todays_show() == null:
			GM.advance_day()
		var res := GM.current_wrestler_node.res
		var opponent := SM.todays_opponent()
		for stat in StatDefs.CORE:
			opponent.set_stat(stat, res.get(stat))
		opponent.personality = res.personality
		opponent.fatigue = res.fatigue
		if not is_equal_approx(opponent.get_combat_score(), ShowManager.player_combat_score(GM.current_wrestler_node)):
			differ.append("seed %d: scores differ" % game_seed)
		var snap := GM.save_state()
		var same_position := _player_match(SM.run_show())
		GM.load_state(snap)
		SM.todays_opponent().rank = "S"
		var headliner := _player_match(SM.run_show())
		if same_position != headliner:
			differ.append("seed %d: %s vs %s" % [game_seed, str(same_position), str(headliner)])
		wins += 1 if same_position[0] else 0
	_assert(differ.is_empty(),
		"20 episodes at equal combat scores: an Opener opponent and a Headliner one give the same result, margin and fame %s" % str(differ))
	_assert(wins >= 6 and wins <= 14, "equal combat scores win about half the time (%d of 20)" % wins)


func _player_match(result: ShowResult) -> Array:
	var seg: ShowSegment = result.segments.filter(func(s: ShowSegment): return s.type == "match" and s.is_player)[0]
	return [seg.player_won, seg.outcome_tier, seg.fame_delta]


# The read comes from the combat-score gap alone, in four buckets.
func _test_matchup_read() -> void:
	var got: Array = []
	for gap in [30.0, 5.0, 4.9, 0.0, -5.0, -5.1, -15.0, -15.1, -60.0]:
		got.append(ShowManager.matchup_read(200.0 + gap, 200.0))
	var want := ["Favored", "Favored", "Even", "Even", "Even", "Underdog", "Underdog", "Outclassed", "Outclassed"]
	_assert(got == want, "gaps +30, +5, +4.9, 0, -5, -5.1, -15, -15.1, -60 read %s" % str(got))
	_assert(ShowManager.matchup_read(45.0, 50.0) == ShowManager.matchup_read(545.0, 550.0),
		"the same gap reads the same at Opener scores and at Headliner scores")


# Before the match, GymHub's show button names the episode, the booked
# opponent, their card position and the read; the match then runs against
# that opponent.
func _test_gymhub_matchup_read() -> void:
	GM.new_game(TRACE_SEED)
	while SM.todays_show() == null:
		GM.advance_day()
	var hub: Control = load("res://scenes/GymHub.tscn").instantiate()
	add_child(hub)
	var button: Button = hub.get_node("Actions/ShowButton")
	var opponent := SM.todays_opponent()
	var read := ShowManager.matchup_read(ShowManager.player_combat_score(GM.current_wrestler_node), opponent.get_combat_score())
	var want := "Work %s: vs %s (%s), %s" % [
		SM.todays_show().payload["show_name"], opponent.display_name, CardPosition.display_name(opponent.rank), read]
	var text := button.text
	var result := SM.run_show()
	var faced: String = result.segments.filter(func(s: ShowSegment): return s.type == "match" and s.is_player)[0].participant_b
	_assert(text == want and faced == opponent.display_name,
		"GymHub reads \"%s\" before the match, and the match is against that opponent" % text)
	GM.advance_day()
	while SM.todays_show() != null:
		GM.advance_day()
	hub.call("_refresh_ui")
	_assert(button.disabled and button.text == "No show today", "with no show today the show button is off (%s)" % button.text)
	remove_child(hub)
	hub.free()


# A match of N wrestlers: the same seed gives the same finals, the winner is
# one of the N, each of N at equal scores wins about 1 time in N, and a
# stronger entrant wins more than that. Two scores are the one-on-one match.
func _test_multi_way_results() -> void:
	var rng := RandomNumberGenerator.new()
	var again := RandomNumberGenerator.new()
	rng.seed = TRACE_SEED
	again.seed = TRACE_SEED
	var finals := ShowManager.roll_finals([100.0, 120.0, 90.0, 110.0], rng)
	_assert(finals == ShowManager.roll_finals([100.0, 120.0, 90.0, 110.0], again) and finals.size() == 4,
		"the same seed gives the same Fatal 4-Way finals %s" % str(finals))
	var rolls := 6000
	var off: Array[String] = []
	for n in [2, 3, 4]:
		var scores: Array = []
		scores.resize(n)
		scores.fill(100.0)
		var wins: Array = []
		wins.resize(n)
		wins.fill(0)
		for _i in rolls:
			var w := ShowManager.winner_index(ShowManager.roll_finals(scores, rng))
			if w < 0 or w >= n:
				off.append("%d-way winner index %d" % [n, w])
				break
			wins[w] += 1
		for c in wins:
			if absf(float(c) / rolls - 1.0 / n) > 0.03:
				off.append("%d-way shares %s" % [n, str(wins)])
				break
	_assert(off.is_empty(), "%d rolls each of 2, 3 and 4 equal scores: the winner is an entrant and each wins about 1 in N %s" % [rolls, str(off)])
	var strong := 0
	for _i in rolls:
		if ShowManager.winner_index(ShowManager.roll_finals([110.0, 100.0, 100.0, 100.0], rng)) == 0:
			strong += 1
	_assert(float(strong) / rolls > 0.4, "10 points above three equals wins a Fatal 4-Way more than 1 in 4 (%.2f)" % (float(strong) / rolls))


# ---------------------------------------------------------------------------
# Titles
# ---------------------------------------------------------------------------

# Each show has a midcard title and a world title, and at the start an NPC
# from its own cast, eligible by card position, holds each one. A champion
# who dies leaves the title vacant, and the titles survive save/load.
func _test_titles_on_shows() -> void:
	GM.new_game(TRACE_SEED)
	var promo := RM.promotion()
	var bad: Array[String] = []
	for show in promo.shows:
		if show.titles.map(func(t: TitleResource): return t.kind) != ["midcard", "world"]:
			bad.append("%s titles %s" % [show.id, str(show.titles)])
		for t in show.titles:
			var champ := RM.get_npc(t.champion_id)
			if champ == null or not (champ.id in show.cast_ids) or not (champ.rank in Titles.KINDS[t.kind]["positions"]):
				bad.append("%s held by %s" % [t.id, t.champion_id])
	_assert(promo.titles().size() == 4 and bad.is_empty(),
		"4 titles, a midcard and a world title per show, each held by an eligible NPC from its show's cast %s" % str(bad))
	var names: Array = promo.titles().map(func(t: TitleResource): return t.display_name)
	var saved: Array = promo.titles().map(func(t: TitleResource): return [t.id, t.champion_id])
	GM.load_state(GM.save_state())
	_assert(RM.promotion().titles().map(func(t: TitleResource): return [t.id, t.champion_id]) == saved,
		"the titles and their champions survive save/load %s" % str(names))
	var title: TitleResource = RM.promotion().shows[1].titles[1]
	RM.get_npc(title.champion_id).lifespan_days = 1
	RM.tick_day()
	_assert(title.champion_id == "", "a champion who dies leaves %s vacant" % title.display_name)


# A No. 1 Contender's match takes the qualifiers with the most wins, up to 4,
# and its size names it.
func _test_contender_field() -> void:
	var q := [["a", 3], ["b", 7], ["c", 5], ["d", 3], ["e", 6]]
	var sizes: Array = []
	for n in range(6):
		sizes.append(Titles.field(q.slice(0, n)).size())
	_assert(sizes == [0, 1, 2, 3, 4, 4] and Titles.field(q) == ["b", "e", "c", "a"],
		"0 to 5 qualifiers give fields of %s; 5 give a Fatal 4-Way of the 4 with the most wins, a tie to the first listed %s" % [
			str(sizes), str(Titles.field(q))])
	_assert([2, 3, 4].map(func(n: int): return Titles.MATCH_NAMES[n]) == ["singles", "Triple Threat", "Fatal 4-Way"],
		"2 qualifiers wrestle singles, 3 a Triple Threat, 4 a Fatal 4-Way")


# On a show's episode in the week before the PLE, its NPC qualifiers for the
# midcard title wrestle one No. 1 Contender's match without the player: none
# makes no contender, one is the contender outright, and 2, 3 or 5 qualifiers
# put 2, 3 or 4 in one match whose winner is the contender.
func _test_contender_booking() -> void:
	var bad: Array[String] = []
	for count in [0, 1, 2, 3, 5]:
		GM.new_game(TRACE_SEED)
		var show: ShowResource = RM.promotion().shows[0]
		var title: TitleResource = show.titles[0]
		var night := _contender_night(show)
		_advance_to(night - 1)
		for n in RM.get_all_npcs():
			n.wins_since_ple = 0
		var eligible: Array = RM.get_cast(show, "").filter(func(n: NPCResource):
			return n.rank in Titles.KINDS["midcard"]["positions"] and n.id != title.champion_id)
		var qualifiers: Array = eligible.slice(0, count)
		for i in qualifiers.size():
			qualifiers[i].wins_since_ple = Titles.CONTENDER_MIN_WINS + i
		var results: Array = qualifiers.map(func(n: NPCResource): return n.wins + n.losses)
		var met: Array = qualifiers.map(func(n: NPCResource): return qualifiers.map(func(o: NPCResource): return _history(n, o.id)))
		_advance_to(night)
		var field: Array = qualifiers.slice(maxi(count - Titles.FIELD_MAX, 0))
		var winner: NPCResource = RM.get_npc(title.contender_id)
		var want_contender: bool = count > 0 and winner != null and winner in field
		var played := field.filter(func(n: NPCResource): return n.wins + n.losses == results[qualifiers.find(n)] + (1 if count > 1 else 0))
		var faced := 0
		if winner != null:
			var w: int = qualifiers.find(winner)
			faced = qualifiers.filter(func(o: NPCResource): return _history(winner, o.id) > met[w][qualifiers.find(o)]).size()
		if not (count == 0 and title.contender_id == "" or want_contender and played.size() == field.size() and faced == field.size() - 1) \
				or not title.booked.is_empty():
			bad.append("%d qualifiers: contender %s, %d of %d entrants played, winner faced %d" % [
				count, title.contender_id, played.size(), field.size(), faced])
	_assert(bad.is_empty(), "0, 1, 2, 3 and 5 NPC qualifiers: no contender, one outright, then singles, a Triple Threat and a Fatal 4-Way whose winner is the contender %s" % str(bad))


# Eligibility is by card position, and a reigning midcard champion is eligible
# for the world title instead of the midcard titles. Qualifying takes the win requirement since the last PLE.
func _test_qualification() -> void:
	var w := Titles.CONTENDER_MIN_WINS
	var got := [
		Titles.qualifies("midcard", "C", false, w), Titles.qualifies("midcard", "B", false, w),
		Titles.qualifies("midcard", "C", false, w - 1), Titles.qualifies("midcard", "A", false, w),
		Titles.qualifies("world", "A", false, w), Titles.qualifies("world", "S", false, w),
		Titles.qualifies("world", "B", false, w), Titles.qualifies("world", "C", true, w),
		Titles.qualifies("midcard", "C", true, w),
	]
	_assert(got == [true, true, false, false, true, true, false, true, false],
		"midcard: Midcard and Upper midcard with %d wins, not %d, not a Main eventer; world: Main event and Headliner, and a midcard champion from Midcard, who no longer qualifies for a midcard title %s" % [w, w - 1, str(got)])


# A qualifying player challenges on the show they worked more episodes of in
# the last 28 days, and only there; episodes before that do not count. As the
# midcard champion they challenge for the world title.
func _test_challenge_show() -> void:
	var bad: Array[String] = []
	for c in [[0, "C", false, 0], [1, "C", false, 0], [1, "C", true, 1]]:
		var favored: int = c[0]
		GM.new_game(TRACE_SEED)
		var shows := RM.promotion().shows
		var night := _contender_night(shows[0])
		_advance_to(night - 1)
		var res := GM.current_wrestler_node.res
		res.card_position = c[1]
		res.wins_since_ple = Titles.CONTENDER_MIN_WINS
		if c[2]:
			shows[1 - favored].titles[0].champion_id = GM.PLAYER_ID
		var other := shows[1 - favored].id
		res.episodes_worked = [[night - 3, shows[favored].id], [night - 10, shows[favored].id], [night - 12, other],
			[night - 30, other], [night - 33, other], [night - 37, other]]
		_advance_to(night + 3)
		var kind: int = c[3]
		var in_picture: Array = shows.map(func(s: ShowResource):
			var t: TitleResource = s.titles[kind]
			return t.contender_id == GM.PLAYER_ID or GM.PLAYER_ID in t.booked.get("ids", []))
		if in_picture != [favored == 0, favored == 1]:
			bad.append("favored %s, %s title: %s" % [shows[favored].id, Titles.KINDS.keys()[kind], str(in_picture)])
	_assert(bad.is_empty(), "2 episodes of one show and 1 of the other in 28 days (3 more before): the player challenges on the first, for the world title as midcard champion %s" % str(bad))


# The player in a No. 1 Contender's Triple Threat: it is their match on that
# episode, and the winner is the contender.
func _test_player_contender_match() -> void:
	GM.new_game(TRACE_SEED)
	var show: ShowResource = RM.promotion().shows[0]
	var title: TitleResource = show.titles[0]
	var night := _contender_night(show)
	_advance_to(night - 1)
	for n in RM.get_all_npcs():
		n.wins_since_ple = 0
	var eligible: Array = RM.get_cast(show, "").filter(func(n: NPCResource):
		return n.rank in Titles.KINDS["midcard"]["positions"] and n.id != title.champion_id)
	for n in eligible.slice(0, 2):
		n.wins_since_ple = Titles.CONTENDER_MIN_WINS
	var res := GM.current_wrestler_node.res
	res.card_position = "C"
	res.wins_since_ple = Titles.CONTENDER_MIN_WINS
	res.episodes_worked = [[night - 7, show.id]]
	_advance_to(night)
	var m: Dictionary = SM.todays_matches()[0]
	_assert(m["title"] == title and m["kind"] == "contender" and m["opponents"] == eligible.slice(0, 2),
		"the player and 2 NPCs qualify: the player's match tonight is the No. 1 Contender's Triple Threat")
	var seg: ShowSegment = SM.run_show().segments.filter(func(s: ShowSegment): return s.type == "match" and s.is_player)[0]
	var want := GM.PLAYER_ID if seg.player_won else title.contender_id
	_assert(title.contender_id == want and title.contender_id in [GM.PLAYER_ID, eligible[0].id, eligible[1].id]
		and title.booked.is_empty() and seg.title_name.begins_with("Triple Threat"),
		"after \"%s\", the winner is the No. 1 Contender (%s)" % [seg.title_name, title.contender_id])


# A Big Four PLE defends all four titles; a regular PLE defends only the
# title with a No. 1 Contender. Wins since the last PLE start again from 0.
func _test_ple_defenses() -> void:
	GM.new_game(TRACE_SEED)
	var promo := RM.promotion()
	for c in [[_ple_day(1), "all 4", [0, 1, 2, 3]], [_ple_day(2), "only the one with a contender", [1]]]:
		_advance_to(c[0] - 1)
		var titles := promo.titles()
		for t in titles:
			t.contender_id = ""
			t.booked = {}
		if c[2].size() == 1:
			titles[1].contender_id = RM.get_cast(promo.shows[0], "S").filter(func(n: NPCResource): return n.id != titles[1].champion_id)[0].id
		var before: Array = titles.map(func(t: TitleResource):
			var champ := RM.get_npc(t.champion_id)
			return [t.champion_id, champ.wins + champ.losses])
		_advance_to(c[0])
		var defended: Array = range(titles.size()).filter(func(i: int):
			var champ := RM.get_npc(before[i][0])
			return titles[i].champion_id != before[i][0] or champ.wins + champ.losses == before[i][1] + 1)
		var leftover: int = RM.get_all_npcs().reduce(func(sum: int, n: NPCResource): return sum + n.wins_since_ple, 0)
		_assert(defended == c[2] and leftover <= c[2].size(),
			"a %s PLE defends %s titles %s; wins since the PLE are only its winners' (%d)" % [
				ScheduleWriters.PLE_TIER_BY_MONTH.get(GameClock.month(c[0]), "regular"), c[1], str(defended), leftover])


# The No. 1 Contender's title shot is their match at the PLE, against the
# champion. It feeds their rivalry with more weight than a match, and the
# winner holds the title.
func _test_title_shot() -> void:
	GM.new_game(TRACE_SEED)
	var ple := _ple_day(2)
	_advance_to(ple - 1)
	var title: TitleResource = RM.promotion().shows[1].titles[0]
	for t in RM.promotion().titles():
		t.contender_id = ""
		t.booked = {}
	title.contender_id = GM.PLAYER_ID
	var champ := title.champion_id
	_advance_to(ple)
	var m: Dictionary = SM.todays_matches()[0]
	_assert(SM.todays_matches().size() == 1 and m["title"] == title and m["kind"] == "title"
		and m["opponents"] == [RM.get_npc(champ)],
		"the player's PLE match is their title shot at the %s against its champion" % title.display_name)
	var won: bool = _player_match(SM.run_show())[0]
	var rel: RelationshipRecord = GM.player_relationships[champ]
	_assert(title.champion_id == (GM.PLAYER_ID if won else champ) and title.booked.is_empty()
		and rel.history[-1]["event"] == ("title_match_win" if won else "title_match_loss"),
		"the title shot is %s and the title goes with it (%s)" % ["won" if won else "lost", title.champion_id])
	var a := RelationshipRecord.create("x", "X", 1)
	var b := RelationshipRecord.create("x", "X", 1)
	a.record_interaction("match_win", 1)
	b.record_interaction("title_match_win", 1)
	_assert(is_equal_approx(b.intensity, a.intensity * RelationshipRecord.TITLE_MATCH_WEIGHT) and b.type == a.type,
		"a title match adds %.1fx a match's rivalry intensity and moves the rivalry like a match (%s)" % [RelationshipRecord.TITLE_MATCH_WEIGHT, b.type])


# A champion's fame from a match is Titles.CHAMPION_FAME times what it would be.
func _test_champion_fame() -> void:
	var bad: Array[String] = []
	var checked := 0
	for game_seed in range(1, 13):
		GM.new_game(game_seed)
		while SM.todays_show() == null:
			GM.advance_day()
		var snap := GM.save_state()
		var plain: float = _player_match(SM.run_show())[2]
		GM.load_state(snap)
		RM.promotion().shows[0].titles[0].champion_id = GM.PLAYER_ID
		var champion: float = _player_match(SM.run_show())[2]
		if plain != 0.0:
			checked += 1
			if not is_equal_approx(champion, plain * Titles.CHAMPION_FAME):
				bad.append("seed %d: %.2f vs %.2f" % [game_seed, champion, plain])
	_assert(checked > 0 and bad.is_empty(), "%d matches: the champion's match fame is %.2fx the same match's without the title %s" % [
		checked, Titles.CHAMPION_FAME, str(bad)])


# The first day after today on which show airs an episode in the week before the PLE.
func _contender_night(show: ShowResource) -> int:
	var day := GM.absolute_day + 1
	while true:
		var e := GM.schedule.show_on(day, RM.promotion().id)
		if e != null and e.payload.get("show_id") == show.id and Titles.is_contender_night(day, RM.promotion().ple_week):
			return day
		day += 1
	return -1


# The PLE day of month m in year 1.
func _ple_day(m: int) -> int:
	return GameClock.day_for(1, m, RM.promotion().ple_week, GameClock.DAYS_PER_WEEK)


func _history(n: NPCResource, other_id: String) -> int:
	return n.relationships[other_id].history.size() if n.relationships.has(other_id) else 0


func _set_record(who: Resource, fame: int, wins: int, losses: int) -> void:
	who.fame = fame
	who.wins_since_push = wins
	who.losses_since_push = losses


func _advance_to_week_start() -> void:
	GM.advance_day()
	while GM.day != 1:
		GM.advance_day()


# ---------------------------------------------------------------------------
# Tours
# ---------------------------------------------------------------------------

func _tour(start: int, length: int, owner: String = ScheduledEntry.OWNER_PLAYER) -> ScheduledEntry:
	return ScheduledEntry.create(
		start, ScheduledEntry.Layer.TOUR, ScheduledEntry.Visibility.PUBLIC, "tour", owner, {}, length
	)


func _test_tour_validation() -> void:
	var rest := Scheduler.REST_DAYS_AFTER_TOUR
	var s := Scheduler.new()
	s.add(ScheduledEntry.create(500, ScheduledEntry.Layer.MONSTER_CLOCK, ScheduledEntry.Visibility.HIDDEN,
		"lifespan_end", ScheduledEntry.OWNER_PLAYER))
	s.add(ScheduledEntry.create(100, ScheduledEntry.Layer.TV, ScheduledEntry.Visibility.PUBLIC,
		"tv", "promo_x", {"show_name": "X"}))
	var ctx := {"contracted_promotion_id": "promo_x"}

	var clear := {"blocked": [], "warnings": []}
	_assert(s.book(_tour(10, 5), ctx) == clear, "a clear 5-day tour books with no warnings")
	var tours_before := s.entries_for(ScheduledEntry.OWNER_PLAYER, "tour").size()
	var overlap := s.book(_tour(12, 5), ctx)
	_assert(overlap["blocked"] == ["no_overlap"], "an overlapping tour is refused (no_overlap) %s" % str(overlap))
	_assert(s.entries_for(ScheduledEntry.OWNER_PLAYER, "tour").size() == tours_before,
		"a refused booking writes nothing")
	_assert(s.validate(_tour(15 + rest, 3), ctx) == clear, "a tour after exactly REST_DAYS_AFTER_TOUR free days is clear")
	_assert(s.validate(_tour(12, 5, "npc_0001"), ctx) == clear, "another owner's tour may overlap the player's")
	_assert(s.validate(_tour(98, 5), {}) == clear, "a tour over a promotion's TV is clear when unsigned")
	var past_life := s.book(_tour(497, 5), ctx)
	_assert(past_life["blocked"] == ["within_lifespan"] and s.entries_on(497).is_empty(),
		"a tour running into the lifespan end is refused (within_lifespan)")
	_assert(s.validate(_tour(490, 10), ctx) == clear, "a tour ending the day before the lifespan end is clear")

	var tired := _tour(15, 3)
	_assert(s.book(tired, ctx) == {"blocked": [], "warnings": ["rest_gap"]} and s.has(tired.id),
		"a tour with no rest after the last books and warns (rest_gap)")
	var over_show := _tour(98, 5)
	_assert(s.book(over_show, ctx) == {"blocked": [], "warnings": ["overlaps_booked_shows"]} and s.has(over_show.id),
		"a tour over the contracted promotion's TV books and warns (overlaps_booked_shows)")


func _test_cancel_on_death_and_retire() -> void:
	for exit in ["die", "retire"]:
		GM.new_game(TRACE_SEED)
		var tour := _tour(GM.absolute_day + 30, 5)
		_assert(GM.book(tour)["blocked"].is_empty() and GM.schedule.has(tour.id),
			"%s: a tour books for the living wrestler" % exit)
		var old_clock := GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER).filter(
			func(e: ScheduledEntry): return e.layer == ScheduledEntry.Layer.MONSTER_CLOCK
		)
		if exit == "die":
			GM.die_current_wrestler()
		else:
			GM.voluntary_retire()
		_assert(not GM.schedule.has(tour.id), "%s: the old wrestler's future tour is cancelled" % exit)
		_assert(old_clock.all(func(e: ScheduledEntry): return not GM.schedule.has(e.id)),
			"%s: the old wrestler's hidden clock is cancelled" % exit)
		var ends := GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER, "lifespan_end")
		_assert(ends.size() == 1 and ends[0].absolute_day == GM.absolute_day + GM.current_wrestler_node.res.lifespan_days,
			"%s: exactly one lifespan_end remains, the new wrestler's" % exit)


# A booked tour holds exactly its days, raises only its focus stats, and pays
# its fame and its move roll on the last day.
func _test_tour_days() -> void:
	GM.new_game(TRACE_SEED)
	var t: Dictionary = Tours.TABLE["strong_style"]
	var res := GM.current_wrestler_node.res
	var before := _core_stats(res)
	var fame_before := res.fame
	var completed: Array = []
	var on_done := func(id: String, move: String): completed.append([id, move])
	GM.tour_completed.connect(on_done)
	_assert(GM.book_tour("strong_style")["blocked"].is_empty() and GM.tour_today() == null,
		"a tour books from tomorrow and leaves today free")
	var held := 0
	for _i in t["days"] + 1:
		GM.advance_day()
		if GM.tour_today() != null:
			held += 1
	GM.tour_completed.disconnect(on_done)
	var after := _core_stats(res)
	var moved: Array = StatDefs.CORE.filter(func(s: String): return after[s] != before[s])
	moved.sort()
	_assert(held == t["days"] and GM.tour_today() == null,
		"the tour holds %d days and frees the next (held %d)" % [t["days"], held])
	_assert(moved == ["power", "toughness"] and after["power"] - before["power"] > 0,
		"only the focus stats rise on tour %s" % str(moved))
	_assert(completed.size() == 1 and res.fame == fame_before + t["fame"]
		and (completed[0][1] == "" or completed[0][1] in res.learned_moves),
		"completion pays the fame and keeps any move it rolls %s" % str(completed))


# Retiring on tour keeps the daily gains and loses the completion reward.
func _test_tour_interrupted() -> void:
	GM.new_game(TRACE_SEED)
	var res := GM.current_wrestler_node.res
	var power_before := res.power
	var tour_id: int = -1
	GM.book_tour("strong_style")
	for _i in 5:
		GM.advance_day()
	tour_id = GM.tour_today().id
	var completed := []
	var on_done := func(id: String, _m: String): completed.append(id)
	GM.tour_completed.connect(on_done)
	GM.voluntary_retire()
	for _i in Tours.TABLE["strong_style"]["days"]:
		GM.advance_day()
	GM.tour_completed.disconnect(on_done)
	_assert(not GM.schedule.has(tour_id) and completed.is_empty(),
		"retiring on tour cancels the rest of it and its completion")
	_assert(res.power > power_before and res.learned_moves.is_empty(),
		"the retired wrestler keeps 5 days of gains (%d -> %d) and learns no move" % [power_before, res.power])



# The move is a roll against the tour's move_chance, from the species pool.
func _test_tour_move_roll() -> void:
	GM.new_game(TRACE_SEED)
	var w := GM.current_wrestler_node
	var r := RandomNumberGenerator.new()
	r.seed = 7
	var learned := 0
	var outside_pool := 0
	for _i in 1000:
		var m := Tours.roll_move(w, "strong_style", r)
		if m != "":
			learned += 1
			if not m in w.res.species.move_pool:
				outside_pool += 1
	var dojo := 0
	for _i in 200:
		if Tours.roll_move(w, "dojo_camp", r) != "":
			dojo += 1
	_assert(learned > 430 and learned < 570 and outside_pool == 0,
		"Strong Style teaches a species move about half the time (%d / 1000)" % learned)
	_assert(dojo == 0, "Dojo Camp never teaches a move (%d / 200)" % dojo)

func _test_gymhub_tour() -> void:
	GM.new_game(TRACE_SEED)
	var hub: Control = load("res://scenes/GymHub.tscn").instantiate()
	add_child(hub)
	var train: Button = hub.get_node("Actions/TrainButton")
	var tour: Button = hub.get_node("Actions/TourButton")
	var days: int = Tours.TABLE["lucha_circuit"]["days"]

	_assert(_book_text(hub, "lucha_circuit").begins_with("Booked Lucha Circuit") and not train.disabled,
		"GymHub books a tour and today stays free")
	(hub.get_node("Actions/RestButton") as Button).pressed.emit()
	_assert(train.disabled and tour.text.contains("day 1/%d" % days),
		"on tour, training waits and the Tour button continues (%s)" % tour.text)
	var presses := 0
	while GM.tour_today() != null:
		tour.pressed.emit()
		presses += 1
	var log_text: String = (hub.get_node("LogPanel") as RichTextLabel).get_parsed_text()
	_assert(presses == days and not train.disabled and tour.text == "Tour" and log_text.contains("Finished Lucha Circuit"),
		"the tour takes %d days off the board (took %d) and reports its end" % [days, presses])

	var again := _book_text(hub, "lucha_circuit")
	_assert(again.begins_with("Booked") and again.contains(Tours.RULE_TEXT["rest_gap"]),
		"a tour right after a tour books and warns about rest: %s" % again)
	var overlap := _book_text(hub, "dojo_camp")
	_assert(overlap.begins_with("Couldn't book") and overlap.contains(Tours.RULE_TEXT["no_overlap"]),
		"an overlapping tour is refused with a reason: %s" % overlap)

	GM.new_game(TRACE_SEED)
	_advance_to(_lifespan_end_day() - 10)
	var late := _book_text(hub, "strong_style")
	_assert(late.begins_with("Couldn't book") and late.contains(Tours.RULE_TEXT["within_lifespan"]) \
		and RegEx.create_from_string("\\d").search(late) == null,
		"a tour past death is refused without naming a day: %s" % late)
	remove_child(hub)
	hub.free()


# The booking dialog's text after GymHub books tour_id. Frees the dialog.
func _book_text(hub: Control, tour_id: String) -> String:
	hub._book_tour(tour_id)
	var dialog: AcceptDialog = hub.get_child(hub.get_child_count() - 1)
	var text := dialog.dialog_text
	dialog.free()
	return text


func _core_stats(res: WrestlerResource) -> Dictionary:
	var out := {}
	for s in StatDefs.CORE:
		out[s] = res.get(s)
	return out


# ---------------------------------------------------------------------------
# Injury rolls (issue #8): at 80+ fatigue each tour day and each match rolls.
# ---------------------------------------------------------------------------

# Books Strong Style and plays into its second day, then sets fatigue and an
# injury chance of 1 so the next roll injures whenever fatigue allows it.
# severe picks GM.rng's next randf against SEVERE_SHARE.
func _on_tour_at(fatigue: int, severe: bool) -> ScheduledEntry:
	GM.new_game(TRACE_SEED)
	GM.book_tour("strong_style")
	GM.advance_day()
	GM.current_wrestler_node.set_stat_absolute("fatigue", fatigue)
	Wrestler.injury_chance = 1.0
	var s := 0
	while true:
		var r := RandomNumberGenerator.new()
		r.seed = s
		if (r.randf() < Wrestler.SEVERE_SHARE) == severe:
			break
		s += 1
	GM.rng.seed = s
	return GM.tour_today()


func _test_injury_tour_roll() -> void:
	_on_tour_at(Wrestler.INJURY_FATIGUE - 1, false)
	var res := GM.current_wrestler_node.res
	var power := res.power
	GM.advance_day()
	_assert(not GM.current_wrestler_node.is_injured() and res.power > power,
		"under %d fatigue a tour day never injures and pays its gains" % Wrestler.INJURY_FATIGUE)

	_on_tour_at(Wrestler.INJURY_FATIGUE, false)
	var w := GM.current_wrestler_node
	var injured := []
	var on_injury := func(severity: String, days: int): injured.append([severity, days])
	GM.wrestler_injured.connect(on_injury)
	GM.advance_day()
	GM.wrestler_injured.disconnect(on_injury)
	Wrestler.injury_chance = Wrestler.DEFAULT_INJURY_CHANCE
	_assert(injured == [["minor", Wrestler.INJURY_REST_DAYS["minor"]]] and w.is_injured(),
		"at %d fatigue a tour day rolls an injury %s" % [Wrestler.INJURY_FATIGUE, str(injured)])

	var snap := GM.save_state()
	GM.new_game(OTHER_SEED)
	GM.load_state(snap)
	_assert(GM.current_wrestler_node.res.injury == "minor"
		and GM.current_wrestler_node.injury_days_left() == Wrestler.INJURY_REST_DAYS["minor"],
		"an injury survives save and load")


# A minor injury lays the wrestler up: the tour holds its days but pays
# nothing, training and shows do nothing, and fatigue stays put. Then the tour
# goes on.
func _test_injury_minor_rest() -> void:
	var tour := _on_tour_at(100, false)
	GM.advance_day()
	Wrestler.injury_chance = Wrestler.DEFAULT_INJURY_CHANCE
	var w := GM.current_wrestler_node
	var before := _core_stats(w.res)
	var fatigue := w.res.fatigue
	var ts := TrainingSystem.new()
	var held := 1   # the day of the injury paid nothing
	while w.injury_days_left() > 1:
		ts.apply_training(w, "Power Drill")
		if SM.todays_show() != null:
			_assert(SM.run_show() == null, "an injured wrestler works no show")
		GM.advance_day()
		held += 1
	ts.free()
	_assert(held == Wrestler.INJURY_REST_DAYS["minor"] and _core_stats(w.res) == before and w.res.fatigue == fatigue,
		"a minor injury forces %d rest days with no gains or recovery (held %d, fatigue %d -> %d)" % [
			Wrestler.INJURY_REST_DAYS["minor"], held, fatigue, w.res.fatigue])
	Wrestler.injury_chance = 0.0
	var power := w.res.power
	GM.advance_day()
	_assert(GM.schedule.has(tour.id) and w.res.power > power, "after a minor injury the tour goes on and pays again")
	Wrestler.injury_chance = Wrestler.DEFAULT_INJURY_CHANCE


# A severe injury cancels the rest of the tour and its completion, and any
# later tour with a day inside the injury. A tour that starts the day the
# wrestler heals stays, and so does the hidden clock.
func _test_injury_severe_cancels_tour() -> void:
	var tour := _on_tour_at(100, true)
	var last_rest := GM.absolute_day + Wrestler.INJURY_REST_DAYS["severe"]
	var overlapping := Tours.entry("lucha_circuit", last_rest)
	var after := Tours.entry("lucha_circuit", last_rest + 1)
	GM.schedule.add(overlapping)
	GM.schedule.add(after)
	var clock := GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER, "lifespan_end")
	var completed := []
	var on_done := func(id: String, _m: String): completed.append(id)
	GM.tour_completed.connect(on_done)
	GM.advance_day()
	Wrestler.injury_chance = Wrestler.DEFAULT_INJURY_CHANCE
	var w := GM.current_wrestler_node
	_assert(w.res.injury == "severe" and w.injury_days_left() == Wrestler.INJURY_REST_DAYS["severe"],
		"a severe injury forces %d rest days" % Wrestler.INJURY_REST_DAYS["severe"])
	_advance_to(tour.last_day() + 1)
	GM.tour_completed.disconnect(on_done)
	_assert(not GM.schedule.has(tour.id) and GM.tour_today() == null and completed.is_empty(),
		"a severe injury cancels the rest of the tour and its completion")
	_assert(not GM.schedule.has(overlapping.id),
		"a severe injury cancels a later tour that starts on its last laid-up day")
	_advance_to(last_rest + 1)
	_assert(GM.schedule.has(after.id) and not w.is_injured() and GM.tour_today() == after,
		"a tour that starts the day the wrestler heals stays booked")
	_assert(clock.all(func(e: ScheduledEntry): return GM.schedule.has(e.id)),
		"a severe injury cancels only tours, not the hidden clock")


# A match at 80+ fatigue rolls too.
func _test_injury_match_roll() -> void:
	GM.new_game(TRACE_SEED)
	while SM.todays_show() == null:
		GM.advance_day()
	GM.current_wrestler_node.set_stat_absolute("fatigue", 100)
	Wrestler.injury_chance = 1.0
	var result := SM.run_show()
	Wrestler.injury_chance = Wrestler.DEFAULT_INJURY_CHANCE
	_assert(result != null and GM.current_wrestler_node.is_injured(), "a match at 100 fatigue rolls an injury")


# ---------------------------------------------------------------------------
# Lives — no player actions, just the clock, until LIVES wrestlers have died
# ---------------------------------------------------------------------------

func _test_lives() -> void:
	GM.new_game(TRACE_SEED)
	_shows_by_week.clear()
	_hint_fires.clear()
	_hints_shown.clear()
	_ples.clear()
	_rounds.clear()
	var started_ms := Time.get_ticks_msec()

	var deaths := 0
	var bad_hint_lives: Array[String] = []
	var off_clock_deaths := 0
	var countdown_mismatches := 0
	var leaks: Array[String] = []
	var end_day := _lifespan_end_day()
	var entries_at_year_20 := 0

	while deaths < LIVES:
		var died := GM.advance_day()
		var today := GM.absolute_day
		if today == 20 * GameClock.DAYS_PER_YEAR:
			entries_at_year_20 = GM.schedule.to_dict()["entries"].size()
		if died:
			deaths += 1
			if today != end_day:
				off_clock_deaths += 1
			var problem := _hint_problem(today)
			if problem != "":
				bad_hint_lives.append(problem)
			_hint_fires.clear()
			end_day = _lifespan_end_day()
		if GM.current_wrestler_node.res.lifespan_days != end_day - today:
			countdown_mismatches += 1
		if died or today % GameClock.DAYS_PER_YEAR == 0:
			leaks.append_array(_view_leaks(today))

	print("[Test] INFO: %d lives took %d days, %d ms" % [
		LIVES, GM.absolute_day, Time.get_ticks_msec() - started_ms
	])
	_assert(off_clock_deaths == 0, "every death fell on its lifespan_end day (%d off)" % off_clock_deaths)
	_assert(countdown_mismatches == 0,
		"lifespan_days always equals lifespan_end day minus today (%d mismatches)" % countdown_mismatches)
	_assert(leaks.is_empty(), "player_view never shows a HIDDEN entry or an unreached HINTED one %s" % str(leaks.slice(0, 5)))
	_assert(bad_hint_lives.is_empty(),
		"every death had a hint at each stage lead %s, the first >= 112 days out, escalating (%d bad) %s" % [
			str(_stage_leads()), bad_hint_lives.size(), str(bad_hint_lives.slice(0, 3))])
	_check_hint_texts(_hints_shown.map(func(h: Array): return h[1]))
	_check_show_placement(GameClock.absolute_week(GM.absolute_day) - 1)
	_check_big_events(GM.year - 1)
	_check_pruned(entries_at_year_20)


# Past entries are pruned at each season boundary: nothing that ended before
# this season's start is left, and the pruned calendar survives save/load.
func _check_pruned(entries_at_year_20: int) -> void:
	var saved := GM.schedule.to_dict()
	var season_start := GameClock.day_for(GM.year, 1, 1, 1)
	var stale: Array = saved["entries"].filter(func(d: Dictionary):
		return int(d["absolute_day"]) + int(d["length_days"]) - 1 < season_start
	)
	print("[Test] INFO: calendar entries after 20 years: %d; after %d years: %d" % [
		entries_at_year_20, GM.year - 1, saved["entries"].size()
	])
	_assert(stale.is_empty(), "after %d years no entry ended before this season's start (%d of %d)" % [
		GM.year - 1, stale.size(), saved["entries"].size()
	])
	_assert(GM.load_state(GM.save_state()) and GM.schedule.to_dict() == saved,
		"the pruned calendar round-trips through save/load")


func _test_prune() -> void:
	var s := Scheduler.new()
	var tv := ScheduledEntry.create(10, ScheduledEntry.Layer.TV, ScheduledEntry.Visibility.PUBLIC,
		"tv", "promo_x", {"show_name": "X"})
	s.add(tv)
	var tour := _tour(20, 5)
	s.add(tour)
	s.prune_before(26)
	_assert(not s.has(tv.id) and s.entries_on(10).is_empty(), "pruning drops an entry that ended before the cutoff")
	_assert(s.book(_tour(26, 3))["warnings"] == ["rest_gap"],
		"a tour that ended the day before pruning still raises the rest warning")


# ---------------------------------------------------------------------------
# Death hints
# ---------------------------------------------------------------------------

# A newborn, unsigned and with no coach, played to its third hint.
func _test_hint_channels() -> void:
	GM.new_game(TRACE_SEED)
	var hint_days := _player_hint_days()
	_hints_shown.clear()
	_advance_to(hint_days[0] - 1)
	_assert(_hints_shown.is_empty(), "no hint shows before the first hint day")
	GM.advance_day()
	var first := _hints_shown.duplicate()
	_assert(first.size() == 1 and first[0][0] == "body_tell",
		"the first hint is a lone body tell %s" % str(first))

	_advance_to(hint_days[2] - 1)
	var press_before := HL.get_by_type("hint").size()
	var shown_before := _hints_shown.size()
	GM.advance_day()
	var third := _hints_shown.slice(shown_before)
	var by_channel := {}
	for h in third:
		by_channel[h[0]] = h[1]
	_assert(by_channel.has("body_tell") and by_channel.has("coach_remark") and by_channel.has("press"),
		"by the third hint the body, the coach and the press all show it %s" % str(third))
	_assert(String(by_channel.get("coach_remark", "")).begins_with(NarrativeLibrary.HINT_FALLBACK_COACH),
		"with no coach assigned, the house trainer speaks the coach remark")
	var press: Array = HL.get_by_type("hint")
	_assert(press.size() == press_before + 1 and press[-1]["text"] == by_channel.get("press"),
		"the press hint lands in the headlines")
	var seen: Array = GM.current_wrestler_node.res.hints_seen.map(func(h: Dictionary): return [h["channel"], h["text"]])
	_assert(seen == _hints_shown, "the wrestler keeps every hint it was shown, in order (%d)" % seen.size())


# Each hint day of one life: the monster after the hint trains and rests no
# better than itself the day before, given the same fatigue and morale, and
# the hint itself takes no core stat away.
func _test_decline() -> void:
	GM.new_game(TRACE_SEED)
	var ts := TrainingSystem.new()
	var worse_gain := 0
	var worse_rest := 0
	var bad: Array[String] = []
	var hint_days := _player_hint_days()
	for i in hint_days.size():
		_advance_to(hint_days[i] - 1)
		var before: WrestlerResource = GM.current_wrestler_node.res.duplicate(true)
		GM.advance_day()
		var after: WrestlerResource = GM.current_wrestler_node.res.duplicate(true)
		for key in StatDefs.CORE:
			if after.get(key) < before.get(key):
				bad.append("stage %d lowered %s" % [i + 1, key])
		var gain_before := _try(ts, before, "Heavy Lifting", 0, 100)
		var gain_after := _try(ts, after, "Heavy Lifting", 0, 100)
		var rest_before := -_try(ts, before, "Rest", 60, 50, "fatigue")
		var rest_after := -_try(ts, after, "Rest", 60, 50, "fatigue")
		if gain_after > gain_before or rest_after > rest_before or gain_after < 0:
			bad.append("stage %d gain %d->%d rest %d->%d" % [i + 1, gain_before, gain_after, rest_before, rest_after])
		worse_gain += int(gain_after < gain_before)
		worse_rest += int(rest_after < rest_before)
	ts.free()
	_assert(bad.is_empty(), "no hint day makes training pay more, rest clear more, or a core stat drop %s" % str(bad))
	_assert(worse_rest == hint_days.size(), "every hint day leaves rest clearing less fatigue (%d of %d)" % [worse_rest, hint_days.size()])
	_assert(worse_gain >= 2, "training gains visibly shrink across the hint days (%d of %d)" % [worse_gain, hint_days.size()])


# One whole life, no reveal: the band walks its stages in order, and no
# readout ever holds a digit (no day count, no date). Then the band and the
# decline survive save/load mid-decline, in memory and through a file.
func _test_life_band() -> void:
	GM.new_game(_seed_with_every_band())
	var bands: Array[String] = [GM.life_band()]
	var digit := RegEx.create_from_string("\\d")
	var leaky: Array[String] = []
	var twilight_snapshot := {}
	var twilight_state := []
	while not GM.advance_day():
		var readout := GM.life_readout()
		if digit.search(readout) != null:
			leaky.append(readout)
		if readout != bands[-1]:
			bands.append(readout)
		if twilight_snapshot.is_empty() and readout == "Twilight":
			twilight_snapshot = GM.save_state()
			twilight_state = _decline_state()
			_assert(GM.save_to_file(SAVE_FILE) == OK, "save file written in the twilight")
	_assert(bands == ["Fresh", "Rising", "In their prime", "Veteran", "Twilight"],
		"the life band walks Fresh, Rising, In their prime, Veteran, Twilight %s" % str(bands))
	_assert(leaky.is_empty(), "no readout in a life without a reveal holds a digit %s" % str(leaky.slice(0, 3)))

	GM.new_game(OTHER_SEED)
	_assert(GM.load_state(twilight_snapshot) and _decline_state() == twilight_state,
		"in-memory save/load mid-decline keeps the band, the decline and the hints %s" % str(twilight_state.slice(0, 2)))
	GM.new_game(OTHER_SEED)
	_assert(GM.load_from_file(SAVE_FILE) and _decline_state() == twilight_state,
		"file save/load mid-decline keeps the band, the decline and the hints")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_FILE))


# The first seed from TRACE_SEED whose wrestler reaches the growth gate before
# the prime turn. A short life turns prime first and never shows Rising.
func _seed_with_every_band() -> int:
	var s := TRACE_SEED
	while true:
		GM.new_game(s)
		var gate := GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER, "growth_gate")
		var prime := GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER, "prime_turn")
		if not gate.is_empty() and gate[0].absolute_day < prime[0].absolute_day:
			return s
		s += 1
	return s


func _decline_state() -> Array:
	var ts := TrainingSystem.new()
	var rest := _try(ts, GM.current_wrestler_node.res, "Rest", 60, 50, "fatigue")
	ts.free()
	return [GM.life_readout(), rest, GM.current_wrestler_node.res.hints_seen.duplicate(true)]


# Only reveal_exact_lifespan puts the death date in the readout, and it stays
# there through save/load.
func _test_reveal() -> void:
	GM.new_game(TRACE_SEED)
	_advance_to(400)
	var date := GameClock.label(_lifespan_end_day())
	var reveals: Array = []
	var on_reveal := func(_w: Wrestler, source: String): reveals.append(source)
	GM.lifespan_revealed.connect(on_reveal)
	_assert(not GM.life_readout().contains(date), "before a reveal the readout has no death date (%s)" % GM.life_readout())
	GM.reveal_exact_lifespan("test_item")
	GM.reveal_exact_lifespan("test_item")
	GM.lifespan_revealed.disconnect(on_reveal)
	_assert(GM.life_readout().contains(date) and reveals == ["test_item"],
		"a reveal puts the exact death date %s in the readout, once (%s)" % [date, GM.life_readout()])
	_advance_to(410)
	_assert(GM.load_state(GM.save_state()) and GM.life_readout().contains(date),
		"the revealed date holds as days pass and through save/load")
	GM.die_current_wrestler()
	_assert(not GM.life_readout().contains("("), "the next wrestler starts unrevealed (%s)" % GM.life_readout())


# GymHub through one whole life: the top bar's Life field, the hint label, the
# status screen and the retire dialog name the band, never a count of days.
func _test_gymhub() -> void:
	GM.new_game(TRACE_SEED)
	var hub: Control = load("res://scenes/GymHub.tscn").instantiate()
	add_child(hub)
	var top_bar: Label = hub.get_node("TopBar/Label")
	var hint_label: Label = hub.get_node("HintLabel")
	var digit := RegEx.create_from_string("\\d")
	var life_field := RegEx.create_from_string("\\| Life: ([^|]*) \\|")
	var bad: Array[String] = []
	var bands := {}
	var hint_lines := {}
	var screens := 0
	while not GM.advance_day():
		var m := life_field.search(top_bar.text)
		var life := m.get_string(1) if m != null else "<no Life field>"
		bands[life] = true
		if m == null or life != GM.life_band() or top_bar.text.contains("days left"):
			bad.append(top_bar.text)
		if hint_label.text != "":
			hint_lines[hint_label.text] = true
		if GM.absolute_day in _player_hint_days():
			var status := _open_status(hub)
			var shown: String = status.get_node("Panel/VBox/LifeLabel").text
			if shown != "Life: %s" % GM.life_band() or status.get_node("Panel/VBox/ScrollContainer/HintList").get_child_count() == 0:
				bad.append("status: %s" % shown)
			status.free()
			screens += 1
			if GM.retire_option_unlocked:
				var problem := _retire_dialog_problem(hub)
				if problem != "":
					bad.append(problem)
	bad.append_array(hint_lines.keys().filter(func(t: String): return digit.search(t) != null))
	remove_child(hub)
	hub.free()
	_assert(bad.is_empty() and screens == ScheduleWriters.HINT_STAGES.size() and hint_lines.size() > 0,
		"GymHub over one life shows bands %s, %d hint lines and %d status screens, never a day count %s" % [
			str(bands.keys()), hint_lines.size(), screens, str(bad.slice(0, 3))])


func _open_status(hub: Control) -> Control:
	var modal: Control = hub.get_node("ModalLayer")
	var before := modal.get_child_count()
	(hub.get_node("Actions/StatusButton") as Button).pressed.emit()
	return modal.get_child(before)


# "" when the retire dialog gives the band for the time left, else its text.
func _retire_dialog_problem(hub: Control) -> String:
	hub._on_retire_pressed()
	var dialog: ConfirmationDialog = hub.get_child(hub.get_child_count() - 1)
	var text := dialog.dialog_text
	dialog.free()
	return "" if text.contains("Life: %s\n" % GM.life_band()) and not text.contains("Days remaining") else "retire: " + text


# Change in stat from one action by a copy of res set to fatigue and morale.
# stat "" sums the core stat gains.
func _try(ts: TrainingSystem, res: WrestlerResource, action: String, fatigue: int, morale: int, stat: String = "") -> int:
	var w := Wrestler.new()
	w.apply_resource(res)
	w.set_stat_absolute("fatigue", fatigue)
	w.set_stat_absolute("morale", morale)
	var keys: Array = [stat] if stat != "" else StatDefs.CORE
	var sum_before := 0
	for k in keys:
		sum_before += int(w.get_stat(k))
	ts.apply_training(w, action)
	var sum_after := 0
	for k in keys:
		sum_after += int(w.get_stat(k))
	w.free()
	return sum_after - sum_before


# No hint line could state a count of days: none holds a digit or an unfilled slot.
func _check_hint_texts(texts: Array) -> void:
	var digit := RegEx.create_from_string("\\d")
	var pool_lines: Array = []
	for channel in NarrativeLibrary.HINT_LINES:
		for pool in NarrativeLibrary.HINT_LINES[channel]:
			pool_lines.append_array(pool)
	var bad := pool_lines.filter(func(t: String): return digit.search(t) != null) \
		+ texts.filter(func(t: String): return digit.search(t) != null or t.contains("{"))
	_assert(not texts.is_empty() and bad.is_empty(),
		"%d hints shown and %d pool lines: no digits, no unfilled slots %s" % [texts.size(), pool_lines.size(), str(bad.slice(0, 3))])


func _player_hint_days() -> Array:
	var days: Array = GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER, "hint").map(
		func(e: ScheduledEntry): return e.absolute_day)
	days.sort()
	return days


func _advance_to(day: int) -> void:
	while GM.absolute_day < day:
		GM.advance_day()


func _stage_leads() -> Array:
	return ScheduleWriters.HINT_STAGES.map(func(s: Dictionary): return s["lead"])


# "" when the hints fired this life landed on every stage lead, the first at
# least 112 days before death_day, with intensity never falling and rising overall.
func _hint_problem(death_day: int) -> String:
	var leads: Array = _hint_fires.map(func(h: Array): return death_day - h[0])
	var intensities: Array = _hint_fires.map(func(h: Array): return h[1])
	var ok: bool = leads == _stage_leads() and not leads.is_empty() and leads[0] >= 112 \
		and intensities[-1] > intensities[0]
	for i in range(1, intensities.size()):
		ok = ok and intensities[i] >= intensities[i - 1]
	return "" if ok else "death@%d leads %s intensities %s" % [death_day, str(leads), str(intensities)]


func _lifespan_end_day() -> int:
	for e in GM.schedule.entries_for(ScheduledEntry.OWNER_PLAYER, "lifespan_end"):
		if e.absolute_day > GM.absolute_day:
			return e.absolute_day
	return -1


func _view_leaks(today: int) -> Array[String]:
	var out: Array[String] = []
	var view := GM.schedule.player_view(maxi(0, today - GameClock.DAYS_PER_YEAR), today + GameClock.DAYS_PER_YEAR, today)
	for e in view:
		if e.visibility == ScheduledEntry.Visibility.HIDDEN \
				or (e.visibility == ScheduledEntry.Visibility.HINTED and e.absolute_day > today):
			out.append("%s@%d" % [e.kind, e.absolute_day])
	return out


# Every elapsed week: one episode of each show on its weekday, carrying the
# show's id, and in week 4 of each month the PLE on day 7.
func _check_show_placement(last_week: int) -> void:
	var bad: Array[String] = []
	var promo := RM.promotion()
	for wk in range(1, last_week + 1):
		var expected: Array = promo.shows.map(func(s: ShowResource): return "%s@%d" % [s.id, s.weekday])
		if (wk - 1) % GameClock.WEEKS_PER_MONTH + 1 == PLE_WEEK_OF_MONTH:
			expected.append("ple@7")
		var got: Array = _shows_by_week.get("%s|%d" % [promo.id, wk], [])
		expected.sort()
		got.sort()
		if got != expected:
			bad.append("%s wk%d %s" % [promo.id, wk, str(got)])
	_assert(bad.is_empty(),
		"%d weeks: each show's episode on its weekday with its id, PLE only on week 4 day 7 %s" % [
			last_week, str(bad.slice(0, 5))
		])


# Every elapsed year: PLE tiers are Big 4 in months 1, 4, 7
# and 10 with month 4 the only flagship; month 6's PLE is a single-night
# tournament; month 12's PLE is the final of rounds on the days just before it.
func _check_big_events(last_year: int) -> void:
	var tiers := {1: "big4", 4: "flagship", 7: "big4", 10: "big4"}
	var tournaments := {6: "single_night", 12: "multi_day"}
	var bad: Array[String] = []
	var promo := RM.promotion()
	for y in range(1, last_year + 1):
		for m in range(1, GameClock.MONTHS_PER_YEAR + 1):
			var ple: Dictionary = _ples.get("%s|%d|%d" % [promo.id, y, m], {})
			if ple.get("tier") != tiers.get(m, "regular") or ple.get("tournament", "") != tournaments.get(m, ""):
				bad.append("%s Yr%d Mo%d %s" % [promo.id, y, m, str(ple)])
		var rounds: Array = _rounds.get("%s|%d" % [promo.id, y], [])
		var final_day := GameClock.day_for(y, 12, PLE_WEEK_OF_MONTH, GameClock.DAYS_PER_WEEK)
		var ok := rounds.size() >= 2
		for i in rounds.size():
			ok = ok and rounds[i] == [final_day - rounds.size() + 1 + i, i + 1, i == rounds.size() - 1]
		if not ok:
			bad.append("%s Yr%d rounds %s" % [promo.id, y, str(rounds)])
	_assert(bad.is_empty(), "%d years: PLE tiers, month 6 single-night and month 12 multi-day tournaments %s" % [
		last_year, str(bad.slice(0, 5))
	])


func _on_entry_fired(e: ScheduledEntry) -> void:
	_fired_today.append("%s:%s" % [e.kind, e.owner_id])
	if e.layer in [ScheduledEntry.Layer.TV, ScheduledEntry.Layer.PLE]:
		var key := "%s|%d" % [e.owner_id, GameClock.absolute_week(e.absolute_day)]
		_shows_by_week.get_or_add(key, []).append("%s@%d" % [e.payload.get("show_id", e.kind), GameClock.day_of_week(e.absolute_day)])
		if e.layer == ScheduledEntry.Layer.PLE:
			_ples["%s|%d|%d" % [e.owner_id, GameClock.year(e.absolute_day), GameClock.month(e.absolute_day)]] = e.payload
	elif e.kind == "tournament_round":
		_rounds.get_or_add("%s|%d" % [e.owner_id, GameClock.year(e.absolute_day)], []).append(
			[e.absolute_day, e.payload["round"], e.payload["final"]])
	elif e.kind == "hint":
		_hint_fires.append([e.absolute_day, int(e.payload["intensity"])])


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
	_fired_today.clear()
	var died := GM.advance_day()
	if SM.todays_show() != null:
		SM.run_show()
	if GM.current_wrestler_node.res.lifespan_days != _lifespan_end_day() - GM.absolute_day:
		_countdown_mismatches += 1
	return _trace_line(died)


func _trace_line(died: bool) -> String:
	var w := GM.current_wrestler_node
	var stats: Array[String] = []
	for key in StatDefs.CORE:
		stats.append(str(int(w.get_stat(key))))
	return "%d|%s|%s|%d|%d|%d|%s|%s|%s|%s" % [
		GM.absolute_day, ",".join(_fired_today), w.get_stage(), int(w.get_stat("days_lived")),
		int(w.get_stat("lifespan_days")), int(w.get_stat("fame")), GM.get_player_rank(),
		",".join(stats), "died" if died else "", ",".join(RM.promotion().titles().map(func(t: TitleResource): return t.champion_id)),
	]


func _world_line() -> String:
	var names: Array[String] = [RM.promotion().display_name]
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
