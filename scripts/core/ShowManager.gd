extends Node
class_name ShowManager

# ---------------------------------------------------------------------------
# ShowManager — autoload alias "SM"
# Books and resolves today's episode or PLE for the player, one per call to
# run_show(). book_episode and book_ple run each episode's and PLE's NPC
# matches and title matches when their entries fire, worked or not.
# ---------------------------------------------------------------------------

signal show_completed(result: ShowResult)
# A title match is booked: ids are its entrants, the champion first when the
# title is held.
signal title_match_booked(title: TitleResource, ids: Array)

const MATCH_ROLL_RANGE := 40.0
const PROMO_ROLL_RANGE := 0.25

# The matchup read: the lowest combat-score gap (player minus opponent) for
# each read, best first; below the last is Outclassed. From measured win rates
# (docs/experiments/matchup-odds.md): Favored wins 2 in 3 or more, Even 1 in 3
# to 2 in 3, Underdog 1 in 10 to 1 in 3, Outclassed under 1 in 10.
const MATCHUP_READS := [[5.0, "Favored"], [-5.0, "Even"], [-15.0, "Underdog"]]

const FAME_WIN_DOMINANT  :=  5.0
const FAME_WIN_CLEAN     :=  3.0
const FAME_WIN_CLOSE     :=  2.0
const FAME_WIN_UPSET     :=  8.0
const FAME_LOSS_DOMINANT := -2.0
const FAME_LOSS_CLOSE    :=  1.0
const FAME_PROMO_STRONG  :=  3.0
const FAME_PROMO_DECENT  :=  1.0
const FAME_PROMO_FLAT    :=  0.0
const FAME_PROMO_HEAT    := -1.0

const SHOW_FATIGUE_COST  := 15.0
const SHOW_STRESS_COST   := 0.02


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

# Returns null when there is no wrestler, or the wrestler is injured and sits it out.
func run_show() -> ShowResult:
	var wrestler: Wrestler = GM.current_wrestler_node
	if wrestler == null:
		push_warning("ShowManager.run_show: no active wrestler")
		return null
	if wrestler.is_injured():
		return null

	var show: ScheduledEntry = todays_show()
	if show == null:
		push_warning("ShowManager.run_show: no episode or PLE today")
		return null

	var matches: Array[Dictionary] = todays_matches()
	var rank: String             = GM.get_player_rank()
	var promo: PromotionResource = RM.promotion()
	var is_ple: bool             = show.layer == ScheduledEntry.Layer.PLE
	var home: ShowResource       = _home(show)
	var result: ShowResult       = ShowResult.new()

	result.promotion_name = promo.display_name
	result.show_name      = show.payload["show_name"]
	result.is_ple         = is_ple
	result.week           = GM.week
	result.month          = GM.month
	result.year           = GM.year

	result.add_segment(_build_show_opener(result, home))
	result.add_segment(_resolve_player_promo(wrestler, rank, promo))
	for m in matches:
		result.add_segment(_resolve_player_match(wrestler, m, rank, promo))

	var bg_count: int = 2 if is_ple else 1
	for _i in range(bg_count):
		var bg_seg: ShowSegment = _resolve_background_segment(rank, home)
		if bg_seg != null:
			result.add_segment(bg_seg)

	result.add_segment(_build_show_closer(result, promo))

	wrestler.add_to_stat("fatigue", SHOW_FATIGUE_COST)
	wrestler.apply_stress(SHOW_STRESS_COST)
	if home != null:
		_record_episode_worked(wrestler.res, home)

	SL.log_event("SHOW — %s | %s | Yr%d Mo%d Wk%d" % [
		result.show_name, result.promotion_name,
		result.year, result.month, result.week,
	])
	for seg in result.segments:
		SL.log_event("  %s" % seg.narrative)

	emit_signal("show_completed", result)
	return result


# The calendar entry for the show the promotion runs today, or null.
func todays_show() -> ScheduledEntry:
	return GM.schedule.show_on(GM.absolute_day, RM.promotion().id)


# The player's singles opponent on today's episode or PLE, or null with no
# show today. Booked on first ask and kept on the show's entry, so the
# matchup read GymHub shows before the match is about the match that runs.
func todays_opponent() -> NPCResource:
	var show := todays_show()
	if show == null:
		return null
	var booked: NPCResource = RM.get_npc(show.payload.get("opponent_id", ""))
	if booked == null:
		booked = _pick_opponent(GM.get_player_rank(), _home(show))
		show.payload["opponent_id"] = booked.id
	return booked


# The player's matches today, each {"title": TitleResource or null, "kind":
# "title", "contender" or "", "opponents": Array of NPCResource}: the title
# matches and No. 1 Contender's match booked for them tonight, else one
# singles match against todays_opponent(). Empty with no show today.
func todays_matches() -> Array[Dictionary]:
	var show := todays_show()
	var out: Array[Dictionary] = []
	if show == null:
		return out
	for t in RM.promotion().titles():
		if t.booked.get("day", -1) == show.absolute_day and GM.PLAYER_ID in t.booked["ids"]:
			out.append({"title": t, "kind": t.booked["kind"], "opponents": _npcs(t.booked["ids"])})
	if out.is_empty():
		out.append({"title": null, "kind": "", "opponents": [todays_opponent()]})
	return out


# The show whose episode entry this is; null for a PLE, which is promotion-wide.
func _home(show: ScheduledEntry) -> ShowResource:
	return RM.promotion().get_show(show.payload.get("show_id", ""))


# The NPCs among ids, in order; the player's id is skipped.
func _npcs(ids: Array) -> Array[NPCResource]:
	var out: Array[NPCResource] = []
	for id in ids:
		if id != GM.PLAYER_ID:
			out.append(RM.get_npc(id))
	return out


# Keeps the episodes of the last Titles.SHOW_CHOICE_DAYS days.
func _record_episode_worked(res: WrestlerResource, home: ShowResource) -> void:
	var today := GM.absolute_day
	res.episodes_worked = res.episodes_worked.filter(func(ep: Array): return ep[0] > today - Titles.SHOW_CHOICE_DAYS)
	res.episodes_worked.append([today, home.id])


# ---------------------------------------------------------------------------
# Show opener / closer
# ---------------------------------------------------------------------------

func _build_show_opener(result: ShowResult, home: ShowResource) -> ShowSegment:
	var seg: ShowSegment = ShowSegment.new()
	seg.type      = "show_frame"
	seg.is_player = false

	seg.narrative = NarrativeLibrary.get_show_frame({
		"promotion": result.promotion_name,
		"title":     _billed_title(home).display_name,
		"is_ple":    result.is_ple,
		"is_opener": true,
	})
	return seg


# The title a show's opener bills: the episode's world title, or on a PLE
# the first show's.
func _billed_title(home: ShowResource) -> TitleResource:
	return (home if home != null else RM.promotion().shows[0]).titles[-1]


func _build_show_closer(result: ShowResult, promo: PromotionResource) -> ShowSegment:
	var seg: ShowSegment = ShowSegment.new()
	seg.type      = "show_frame"
	seg.is_player = false
	seg.narrative = NarrativeLibrary.get_show_frame({
		"promotion": result.promotion_name,
		"is_ple":    result.is_ple,
		"is_opener": false,
	})
	return seg


# ---------------------------------------------------------------------------
# Player promo resolution
# ---------------------------------------------------------------------------

func _resolve_player_promo(
	wrestler: Wrestler,
	rank: String,
	promo: PromotionResource
) -> ShowSegment:
	var seg: ShowSegment  = ShowSegment.new()
	seg.type              = "promo"
	seg.is_player         = true
	seg.participant_a     = wrestler.get_display_name()

	var seg_type: String        = "ring_solo"
	var partner_npc: NPCResource = null
	var rel_type: String        = ""

	var hot_rel: RelationshipRecord = _get_hottest_player_relationship(rank)
	if hot_rel != null:
		var rm: RosterManager = get_node("/root/RM")
		var npc: NPCResource  = rm.get_npc(hot_rel.other_id)
		if npc != null:
			partner_npc       = npc
			seg.participant_b = npc.display_name
			rel_type          = hot_rel.type
			if hot_rel.has_heat():
				seg_type = "ring_confrontation"
			else:
				seg_type = "backstage_duo"

	var base_score: float  = _player_promo_score(wrestler)
	var roll: float        = (GM.rng.randf() * PROMO_ROLL_RANGE) - (PROMO_ROLL_RANGE * 0.5)
	var final_score: float = clamp(base_score + roll, 0.0, 1.0)

	var outcome_tier: String = _promo_tier_from_score(final_score)
	seg.outcome_tier         = outcome_tier

	var fame_delta: float = _promo_fame_delta(outcome_tier) * CardPosition.prestige(rank)
	wrestler.add_to_stat("fame", fame_delta)
	seg.fame_delta = fame_delta

	if partner_npc != null:
		var event_type: String = "promo_confrontation" if hot_rel.has_heat() else "promo_ally"
		GM.record_player_interaction(partner_npc.id, event_type)
		_record_npc_interaction(partner_npc, "player", event_type)
		seg.relationship_event = event_type

	seg.narrative = NarrativeLibrary.get_promo_result({
		"a":                wrestler.get_display_name(),
		"b":                seg.participant_b,
		"segment_type":     seg_type,
		"outcome_tier":     outcome_tier,
		"relationship_type": rel_type,
		"promotion":        promo.display_name,
	})

	if outcome_tier == "strong":
		wrestler.trigger_event("crowd_loved")
	elif outcome_tier == "heat":
		wrestler.trigger_event("crowd_ignored")

	if outcome_tier in ["strong", "heat"]:
		_add_headline("win_dominant", {
			"a":         wrestler.get_display_name(),
			"promotion": promo.display_name,
		})

	return seg


# ---------------------------------------------------------------------------
# Player match resolution
# ---------------------------------------------------------------------------

# One of todays_matches(): singles, a No. 1 Contender's match of up to four,
# or a title match.
func _resolve_player_match(
	wrestler: Wrestler,
	m: Dictionary,
	rank: String,
	promo: PromotionResource
) -> ShowSegment:
	var opponents: Array = m["opponents"]
	var title: TitleResource = m["title"]
	var kind: String = m["kind"]
	var names: Array = opponents.map(func(n: NPCResource): return n.display_name)

	var seg: ShowSegment  = ShowSegment.new()
	seg.type              = "match"
	seg.is_player         = true
	seg.participant_a     = wrestler.get_display_name()
	seg.participant_b     = ", ".join(names)
	if title != null:
		seg.is_title_match = true
		seg.title_name     = Titles.match_label(title, kind, opponents.size() + 1)

	var player_score: float = player_combat_score(wrestler)
	var scores: Array = [player_score]
	for n in opponents:
		scores.append(n.get_combat_score())
	var finals: Array[float] = roll_finals(scores, GM.rng)
	var w: int               = winner_index(finals)
	var player_won: bool     = w == 0

	# The margin is to the best other final when the player wins, and to the
	# winner's when they lose.
	var rival_final: float = finals[w]
	if player_won:
		rival_final = finals.slice(1).max()
	var margin_pct: float = abs(finals[0] - rival_final) / max(finals[0], rival_final)
	var was_upset: bool   = player_won and scores.slice(1).max() > player_score * 1.2

	var outcome_tier: String = _match_outcome_tier(player_won, margin_pct, was_upset)
	seg.outcome_tier         = outcome_tier
	seg.player_won           = player_won

	var fame_delta: float = _match_fame_delta(outcome_tier, player_won) * CardPosition.prestige(rank) \
		* _fame_factor(GM.PLAYER_ID)
	wrestler.add_to_stat("fame", fame_delta)
	seg.fame_delta = fame_delta

	wrestler.record_match(player_won)
	for i in opponents.size():
		opponents[i].record_result(w == i + 1)

	var winner_id: String = GM.PLAYER_ID if player_won else opponents[w - 1].id
	var champion_before: String = title.champion_id if title != null else ""
	if kind == "title":
		seg.title_changed = _crown(title, winner_id)
	elif kind == "contender":
		title.contender_id = winner_id
	if title != null:
		title.booked = {}

	var prefix: String = "title_" if kind == "title" else ""
	var match_event: String = prefix + ("match_win" if player_won else "match_loss")
	for n in opponents:
		GM.record_player_interaction(n.id, match_event)
		_record_npc_interaction(n, GM.PLAYER_ID, prefix + ("match_loss" if player_won else "match_win"))
		n.add_to_stat("fatigue", 10.0)
	seg.relationship_event = match_event
	GM.roll_player_injury()

	var winner_name: String = wrestler.get_display_name() if player_won else names[w - 1]
	var loser_names: Array  = names.duplicate()
	if not player_won:
		loser_names[w - 1] = wrestler.get_display_name()
	var move: String = _get_finish_move(wrestler)
	if kind == "title":
		var champ_name: String = _name(champion_before) if champion_before != "" else ", ".join(loser_names)
		seg.narrative = NarrativeLibrary.get_title_result({
			"champ":        champ_name,
			"challenger":   winner_name if seg.title_changed else ", ".join(loser_names),
			"title":        title.display_name,
			"new_champion": seg.title_changed,
		})
	else:
		seg.narrative = NarrativeLibrary.get_match_result({
			"winner":       winner_name,
			"loser":        ", ".join(loser_names),
			"outcome_tier": outcome_tier,
			"player_won":   player_won,
			"move":         move,
		})

	var headline_type: String = ""
	if was_upset:
		headline_type = "win_upset"
	elif kind == "title":
		headline_type = "title_change" if seg.title_changed else "title_retained"
	elif outcome_tier == "dominant" and player_won:
		headline_type = "win_dominant"

	if headline_type != "":
		_add_headline(headline_type, {
			"winner":     winner_name,
			"loser":      ", ".join(loser_names),
			"champ":      _name(champion_before) if champion_before != "" else winner_name,
			"challenger": winner_name if seg.title_changed else ", ".join(loser_names),
			"title":      title.display_name if title != null else "",
			"promotion":  promo.display_name,
		})

	return seg


# ---------------------------------------------------------------------------
# Background NPC segment
# ---------------------------------------------------------------------------

func _resolve_background_segment(rank: String, home: ShowResource) -> ShowSegment:
	var rm: RosterManager       = get_node("/root/RM")
	var npcs_at_rank: Array     = rm.get_cast(home, rank)
	if npcs_at_rank.size() < 2:
		return null

	GM.rng_shuffle(npcs_at_rank)
	var npc_a: NPCResource = npcs_at_rank[0]
	var npc_b: NPCResource = npcs_at_rank[1]

	var seg: ShowSegment  = ShowSegment.new()
	seg.type              = "match"
	seg.is_player         = false
	seg.participant_a     = npc_a.display_name
	seg.participant_b     = npc_b.display_name

	var finals: Array[float] = _resolve_npc_match([npc_a, npc_b], null)
	var a_won: bool          = winner_index(finals) == 0
	var margin: float        = abs(finals[0] - finals[1]) / max(finals[0], finals[1])
	var tier: String         = _match_outcome_tier(true, margin, false)

	seg.outcome_tier = tier
	seg.player_won   = false
	seg.narrative = NarrativeLibrary.get_match_result({
		"winner":       npc_a.display_name if a_won else npc_b.display_name,
		"loser":        npc_b.display_name if a_won else npc_a.display_name,
		"outcome_tier": tier,
		"player_won":   false,
	})

	return seg


# One match among NPCs, of any size. Records every result, gives the winner
# 1 fame (more for a champion), and feeds the rivalry between the winner and
# each loser, with more weight for a title match. Returns the finals.
func _resolve_npc_match(npcs: Array, title: TitleResource) -> Array[float]:
	var finals := roll_finals(npcs.map(func(n: NPCResource): return n.get_combat_score()), GM.rng)
	var w := winner_index(finals)
	var winner: NPCResource = npcs[w]
	winner.add_to_stat("fame", 1.0 * _fame_factor(winner.id))
	var prefix := "title_" if title != null else ""
	for i in npcs.size():
		npcs[i].record_result(i == w)
		if i != w:
			_record_npc_interaction(winner, npcs[i].id, prefix + "match_win")
			_record_npc_interaction(npcs[i], winner.id, prefix + "match_loss")
	return finals


# ---------------------------------------------------------------------------
# Titles: the episode card, No. 1 Contender's matches and title matches
# ---------------------------------------------------------------------------

# An episode's NPC matches, run when the episode's entry fires whether or not
# the player works it. In the week before the PLE the show books one No. 1
# Contender's match per title; on other episodes each title may be defended.
# Then the rest of the show's cast pairs off at each card position.
func book_episode(e: ScheduledEntry) -> void:
	var show := _home(e)
	var contender_night := Titles.is_contender_night(e.absolute_day, RM.promotion().ple_week)
	var busy: Array = []
	for title in show.titles:
		if contender_night:
			busy.append_array(_book_contender_match(title, show, e.absolute_day))
		elif title.champion_id != "" and GM.rng.randf() < Titles.EPISODE_DEFENSE_CHANCE:
			busy.append_array(_book_title_match(title, _title_match_entrants(title, show, busy), e.absolute_day))
	for rank in CardPosition.ORDER:
		var pool: Array = RM.get_cast(show, rank).filter(func(n: NPCResource): return not n.id in busy)
		GM.rng_shuffle(pool)
		for i in range(0, pool.size() - 1, 2):
			_resolve_npc_match([pool[i], pool[i + 1]], null)


# The PLE: a No. 1 Contender's match the player missed goes on without them;
# then each title with a No. 1 Contender is defended, and on a Big Four PLE
# every title is. Wins since the last PLE start again from 0 before the
# title matches.
func book_ple(e: ScheduledEntry) -> void:
	var promo := RM.promotion()
	var big_four := Titles.is_big_four(e.payload.get("tier", ""))
	var defenses: Array = []
	var busy: Array = []
	for show in promo.shows:
		for title in show.titles:
			if title.booked.get("kind") == "contender":
				_settle_contender_match(title)
			title.booked = {}
			if big_four or title.contender_id != "":
				var ids := _title_match_entrants(title, show, busy)
				busy.append_array(ids)
				defenses.append([title, ids])
			title.contender_id = ""
	GM.current_wrestler_node.res.wins_since_ple = 0
	for npc in RM.get_all_npcs():
		npc.wins_since_ple = 0
	for d in defenses:
		_book_title_match(d[0], d[1], e.absolute_day)


# Books the No. 1 Contender's match for title on show from its qualifiers:
# the player when this is the show they challenge on, and the show's NPCs.
# One qualifier is the No. 1 Contender outright. Returns the entrants.
func _book_contender_match(title: TitleResource, show: ShowResource, day: int) -> Array:
	var promo := RM.promotion()
	var qualifiers: Array = []
	for npc in RM.get_cast(show, ""):
		if npc.id != title.champion_id \
				and Titles.qualifies(title.kind, npc.rank, promo.holds(npc.id, "midcard"), npc.wins_since_ple):
			qualifiers.append([npc.id, npc.wins_since_ple])
	if _player_challenges(title, show, day):
		qualifiers.append([GM.PLAYER_ID, GM.current_wrestler_node.res.wins_since_ple])
	var ids := Titles.field(qualifiers)
	if ids.size() == 1:
		title.contender_id = ids[0]
	elif GM.PLAYER_ID in ids:
		title.booked = {"kind": "contender", "day": day, "ids": ids}
	elif ids.size() > 1:
		var npcs := _npcs(ids)
		title.contender_id = npcs[winner_index(_resolve_npc_match(npcs, null))].id
	return ids


# True when the player qualifies for title, is not already in this cycle's
# title picture, and show is the one they challenge on.
func _player_challenges(title: TitleResource, show: ShowResource, day: int) -> bool:
	var promo := RM.promotion()
	var res := GM.current_wrestler_node.res
	if title.champion_id == GM.PLAYER_ID \
			or not Titles.qualifies(title.kind, res.card_position, promo.holds(GM.PLAYER_ID, "midcard"), res.wins_since_ple):
		return false
	for t in promo.titles():
		if t.contender_id == GM.PLAYER_ID or GM.PLAYER_ID in t.booked.get("ids", []):
			return false
	return Titles.challenge_show(promo.shows, res.episodes_worked, day) == show


# A No. 1 Contender's match the player was booked in but did not work goes on
# without them.
func _settle_contender_match(title: TitleResource) -> void:
	var npcs := _npcs(title.booked["ids"])
	title.booked = {}
	if npcs.size() == 1:
		title.contender_id = npcs[0].id
	elif npcs.size() > 1:
		title.contender_id = npcs[winner_index(_resolve_npc_match(npcs, null))].id


# The champion and the No. 1 Contender. A vacant title or a missing
# contender is filled by the eligible NPCs on show's cast with the most wins
# since the last PLE who are not busy in another title match tonight.
func _title_match_entrants(title: TitleResource, show: ShowResource, busy: Array) -> Array:
	var ids: Array = [title.champion_id, title.contender_id].filter(func(id: String): return id != "")
	var promo := RM.promotion()
	var fill: Array = []
	for n in RM.get_cast(show, ""):
		if not n.id in ids and not n.id in busy and Titles.is_eligible(title.kind, n.rank, promo.holds(n.id, "midcard")):
			fill.append([n.id, n.wins_since_ple])
	ids.append_array(Titles.field(fill).slice(0, 2 - ids.size()))
	return ids


# A title match among ids, tonight: NPC-only matches resolve now, and one with
# the player waits for them to work the show. Returns the entrants.
func _book_title_match(title: TitleResource, ids: Array, day: int) -> Array:
	if ids.size() < 2:
		return []
	title_match_booked.emit(title, ids)
	if GM.PLAYER_ID in ids:
		title.booked = {"kind": "title", "day": day, "ids": ids}
	else:
		var npcs := _npcs(ids)
		_crown(title, npcs[winner_index(_resolve_npc_match(npcs, title))].id)
	return ids


# Makes winner_id the champion if they are not already. Returns true on a
# title change.
func _crown(title: TitleResource, winner_id: String) -> bool:
	if winner_id == title.champion_id:
		return false
	var old_champion := title.champion_id
	title.champion_id = winner_id
	title.reign_days = 0
	if winner_id == GM.PLAYER_ID:
		GM.current_wrestler_node.record_championship(title.id)
	else:
		RM.get_npc(winner_id).championships_held.append(title.id)
	SL.log_event("TITLE CHANGE — %s wins the %s%s" % [
		_name(winner_id), title.display_name, " from %s" % _name(old_champion) if old_champion != "" else ""])
	return true


# Titles.CHAMPION_FAME for a reigning champion, else 1.
func _fame_factor(wrestler_id: String) -> float:
	return Titles.CHAMPION_FAME if RM.promotion().holds(wrestler_id) else 1.0


func _name(wrestler_id: String) -> String:
	if wrestler_id == GM.PLAYER_ID:
		return GM.current_wrestler_node.get_display_name()
	return RM.get_npc(wrestler_id).display_name


# ---------------------------------------------------------------------------
# Opponent selection
# ---------------------------------------------------------------------------

# A rival or enemy at the player's card position comes first, from either
# show. Otherwise the opponent is drawn from home's cast at the player's card
# position (every cast on a PLE), and rivals and enemies at other positions
# join that draw.
func _pick_opponent(rank: String, home: ShowResource) -> NPCResource:
	var hot_rels: Array = GM.get_player_relationships_of_type(RelationshipRecord.TYPE_RIVAL) \
		+ GM.get_player_relationships_of_type(RelationshipRecord.TYPE_ENEMY)
	var rm: RosterManager = get_node("/root/RM")
	var elsewhere: Array = []
	for rel in hot_rels:
		var npc: NPCResource = rm.get_npc(rel.other_id)
		if npc == null:
			continue
		if npc.rank == rank:
			return npc
		elsewhere.append(npc)
	var pool: Array = rm.get_cast(home, rank)
	if pool.is_empty():
		pool.append(rm.generate_transient_opponent(rank, home))
	pool.append_array(elsewhere)
	return pool[GM.rng.randi() % pool.size()]


# ---------------------------------------------------------------------------
# Score helpers
# ---------------------------------------------------------------------------

# A match of any size: each wrestler's combat score plus their roll, in
# entrant order. Card position never enters it (ADR 0002). With two scores it
# is the one-on-one match; at equal scores each of N wins 1 time in N.
static func roll_finals(scores: Array, rng: RandomNumberGenerator) -> Array[float]:
	var finals: Array[float] = []
	for s in scores:
		finals.append(s + (rng.randf() + rng.randf()) * 0.5 * MATCH_ROLL_RANGE)
	return finals


# The index of the highest final. A tie goes to the earlier entrant.
static func winner_index(finals: Array[float]) -> int:
	var best := 0
	for i in range(1, finals.size()):
		if finals[i] > finals[best]:
			best = i
	return best


static func matchup_read(player_score: float, opponent_score: float) -> String:
	for r in MATCHUP_READS:
		if player_score - opponent_score >= r[0]:
			return r[1]
	return "Outclassed"


static func player_combat_score(wrestler: Wrestler) -> float:
	var base: float = (
		wrestler.get_stat("technique") * 0.25 +
		wrestler.get_stat("power")     * 0.25 +
		wrestler.get_stat("stamina")   * 0.20 +
		wrestler.get_stat("toughness") * 0.15 +
		wrestler.get_stat("agility")   * 0.10 +
		wrestler.get_stat("charisma")  * 0.05
	)

	var personality_bonus: float = 0.0
	for stat in StatDefs.CORE:
		personality_bonus += float(PersonalityDefs.get_modifier(
			wrestler.res.personality, stat
		))
	personality_bonus /= float(StatDefs.CORE.size())
	base *= (1.0 + personality_bonus * 0.1)

	var fatigue_factor: float = lerp(1.0, 0.3, wrestler.get_stat("fatigue") / 100.0)
	base *= fatigue_factor

	return base


func _player_promo_score(wrestler: Wrestler) -> float:
	var fame_factor: float    = wrestler.get_stat("fame") / 100.0
	var morale_factor: float  = lerp(0.8, 1.1, wrestler.get_stat("morale") / 100.0)
	var personality_mod: float = _player_promo_personality_mod(wrestler.res.personality)
	return clamp(fame_factor * morale_factor + personality_mod, 0.0, 1.0)


func _player_promo_personality_mod(personality: String) -> float:
	match personality:
		"showman":    return  0.20
		"passionate": return  0.15
		"confident":  return  0.15
		"cunning":    return  0.10
		"proud":      return  0.05
		"anxious":    return -0.15
		"melancholy": return -0.10
		"bitter":     return -0.10
		"lethargic":  return -0.05
	return 0.0


# ---------------------------------------------------------------------------
# Outcome tier helpers
# ---------------------------------------------------------------------------

func _match_outcome_tier(won: bool, margin_pct: float, was_upset: bool) -> String:
	if was_upset:
		return "upset"
	if not won:
		return "dominant" if margin_pct > 0.30 else "close"
	if margin_pct > 0.30:
		return "dominant"
	if margin_pct > 0.15:
		return "clean"
	return "close"


func _promo_tier_from_score(score: float) -> String:
	if score >= 0.75: return "strong"
	if score >= 0.50: return "decent"
	if score >= 0.25: return "flat"
	return "heat"


# ---------------------------------------------------------------------------
# Fame delta helpers
# ---------------------------------------------------------------------------

func _match_fame_delta(outcome_tier: String, player_won: bool) -> float:
	if player_won:
		match outcome_tier:
			"dominant": return FAME_WIN_DOMINANT
			"clean":    return FAME_WIN_CLEAN
			"close":    return FAME_WIN_CLOSE
			"upset":    return FAME_WIN_UPSET
	else:
		match outcome_tier:
			"dominant": return FAME_LOSS_DOMINANT
			"close":    return FAME_LOSS_CLOSE
	return 0.0


func _promo_fame_delta(outcome_tier: String) -> float:
	match outcome_tier:
		"strong": return FAME_PROMO_STRONG
		"decent": return FAME_PROMO_DECENT
		"flat":   return FAME_PROMO_FLAT
		"heat":   return FAME_PROMO_HEAT
	return 0.0


# ---------------------------------------------------------------------------
# Relationship helpers
# ---------------------------------------------------------------------------

func _get_hottest_player_relationship(rank: String) -> RelationshipRecord:
	var rels: Array = GM.get_player_relationships_sorted()
	var rm: RosterManager = get_node("/root/RM")
	for rel in rels:
		var r: RelationshipRecord = rel as RelationshipRecord
		if r == null or not r.is_program_eligible():
			continue
		var npc: NPCResource = rm.get_npc(r.other_id)
		if npc != null and npc.rank == rank:
			return r
	return null


func _record_npc_interaction(
	npc: NPCResource,
	other_id: String,
	event_type: String
) -> void:
	if not npc.relationships.has(other_id):
		var other_name: String = ""
		if other_id == "player":
			other_name = GM.current_wrestler_node.get_display_name() \
				if GM.current_wrestler_node != null else "Player"
		else:
			var rm: RosterManager    = get_node("/root/RM")
			var other_npc: NPCResource = rm.get_npc(other_id)
			other_name = other_npc.display_name if other_npc != null else other_id
		npc.relationships[other_id] = RelationshipRecord.create(
			other_id, other_name, GM.absolute_week()
		)
	var rel: RelationshipRecord = npc.relationships[other_id]
	rel.record_interaction(event_type, GM.absolute_week())


# ---------------------------------------------------------------------------
# Headline helper — routes through HL autoload safely
# ---------------------------------------------------------------------------

func _add_headline(headline_type: String, params: Dictionary) -> void:
	var text: String = NarrativeLibrary.get_headline(headline_type, params)
	if text == "":
		return
	if has_node("/root/HL"):
		var hl: HeadlineLog = get_node("/root/HL")
		hl._add_entry(text, headline_type)


# ---------------------------------------------------------------------------
# Misc helpers
# ---------------------------------------------------------------------------

func _get_finish_move(wrestler: Wrestler) -> String:
	if wrestler.res != null and not wrestler.res.learned_moves.is_empty():
		return wrestler.res.learned_moves[GM.rng.randi() % wrestler.res.learned_moves.size()]
	return "signature move"
