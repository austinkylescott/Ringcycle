class_name Tours

# ---------------------------------------------------------------------------
# Tours — 2 to 3 weeks away from the gym. A booked tour is one TOUR entry on
# GM.schedule that locks its days. Each locked day applies the tour's daily
# gains in place of a player action (GM._on_tour_day); the last day pays the
# completion reward. A monster that dies or retires on tour keeps the daily
# gains already earned and loses the completion reward.
# ---------------------------------------------------------------------------

# daily: base gains per tour day, scaled like training (growth multiplier and
# training efficiency). fame and the move arrive only on completion.
const TABLE := {
	"strong_style": {
		"name": "Strong Style Excursion", "days": 21,
		"daily": {"power": 3, "toughness": 2}, "fame": 6, "teaches_move": true,
	},
	"lucha_circuit": {
		"name": "Lucha Circuit", "days": 14,
		"daily": {"agility": 3, "charisma": 2}, "fame": 4, "teaches_move": true,
	},
	"dojo_camp": {
		"name": "Dojo Camp", "days": 21,
		"daily": {"technique": 3, "stamina": 2}, "fame": 2, "teaches_move": false,
	},
}

# PENDING OPERATOR DECISION: gain size against training, fatigue per tour day,
# and whether the move is guaranteed. docs/experiments/tour-payoff.md has the
# numbers for each option. The payoff runner overrides this per arm.
const DEFAULT_TUNING := {"gain_scale": 1.0, "fatigue_per_day": 4, "move_chance": 1.0}
static var tuning: Dictionary = DEFAULT_TUNING.duplicate()

# What the player reads for each booking rule the tour breaks.
const RULE_TEXT := {
	"no_overlap":            "You're already on a tour for some of those days.",
	"within_lifespan":       "The promoter takes one look at you and passes. Your body won't hold up for this one.",
	"rest_gap":              "You'll leave with little rest since your last tour. Expect to arrive tired.",
	"overlaps_booked_shows": "This tour runs over your promotion's shows. You'll miss them.",
}


static func entry(tour_id: String, start_day: int) -> ScheduledEntry:
	var t: Dictionary = TABLE[tour_id]
	return ScheduledEntry.create(
		start_day, ScheduledEntry.Layer.TOUR, ScheduledEntry.Visibility.PUBLIC, "tour",
		ScheduledEntry.OWNER_PLAYER, {"tour_id": tour_id, "name": t["name"]}, t["days"]
	)


# One tour day's effective change to w.
static func daily_delta(w: Wrestler, tour_id: String) -> Dictionary:
	var base := {"fatigue": tuning["fatigue_per_day"]}
	for stat in TABLE[tour_id]["daily"]:
		base[stat] = TABLE[tour_id]["daily"][stat] * tuning["gain_scale"]
	return TrainingSystem.compute_effective_delta(w, base)


# The first move of the species' pool w has not learned, or "".
static func next_move(w: Wrestler) -> String:
	if w.res.species == null:
		return ""
	for m in w.res.species.move_pool:
		if not m in w.res.learned_moves:
			return m
	return ""


# "Strong Style Excursion — 21 days (Power, Toughness)"
static func label(tour_id: String) -> String:
	var t: Dictionary = TABLE[tour_id]
	var stats: Array = t["daily"].keys().map(func(s: String): return s.capitalize())
	return "%s — %d days (%s)" % [t["name"], t["days"], ", ".join(stats)]
