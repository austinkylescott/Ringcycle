class_name ScheduleWriters

# ---------------------------------------------------------------------------
# ScheduleWriters — everything that puts entries on GM.schedule.
# Each writer is idempotent: running it twice for the same input writes nothing new.
# ---------------------------------------------------------------------------

# The hint stages before a hidden death, earliest first. lead: days before
# death. intensity rises toward it. channels: how the stage reaches the player.
const HINT_STAGES := [
	{"lead": 112, "intensity": 1, "channels": ["body_tell", "stat_dip"]},
	{"lead": 84,  "intensity": 2, "channels": ["body_tell", "coach_remark", "stat_dip"]},
	{"lead": 56,  "intensity": 3, "channels": ["body_tell", "coach_remark", "press", "stat_dip"]},
	{"lead": 28,  "intensity": 4, "channels": ["body_tell", "coach_remark", "press", "stat_dip"]},
	{"lead": 7,   "intensity": 5, "channels": ["body_tell", "coach_remark", "press", "stat_dip"]},
]

# Every month's PLE is a big event. Months not listed are "regular".
const PLE_TIER_BY_MONTH := {1: "big4", 4: "flagship", 7: "big4", 10: "big4"}

# The tournaments of each season. A tournament's final is its month's PLE.
# single_night: the PLE is the whole tournament.
# multi_day: one TENTPOLE round entry per day, the last round on the PLE day.
const TOURNAMENTS := [
	{"month": 6,  "format": "single_night"},
	{"month": 12, "format": "multi_day", "rounds": 4},
]
# PENDING OPERATOR DECISION: names
const TOURNAMENT_NAME := "%s Grand Prix"

# Surprises are rolled in exactly one place (roll_surprise). The mode picks
# when: all at once when a season is written, or each day as it arrives.
# PREROLL_SEASON, chosen by experiment 2 (docs/experiments/calendar-experiments.md):
# a pending surprise is on the schedule before it fires, and the player's
# choices cannot re-roll the current or next season's surprises.
enum SurpriseMode { PREROLL_SEASON, ROLL_ON_DAY }
const SURPRISE_MODE := SurpriseMode.PREROLL_SEASON
const SURPRISE_CHANCE_PER_DAY := 0.02

# Effect-free surprise kinds: firing one only writes its headline.
const SURPRISE_HEADLINES := {
	"surprise_backstage_rumor": "Rumors are swirling backstage about a shake-up.",
	"surprise_crowd_buzz":      "Fans can't stop talking about last week's card.",
}


# Writes one season of PUBLIC TV and PLE entries for the promotion.
# Each show airs one TV episode a week on its weekday, carrying the show's id.
# The PLE runs on day 7 of ple_week and takes the slot of any show that airs
# that day. Its payload carries its tier and, in a tournament month, the
# tournament format.
static func write_season(schedule: Scheduler, promo: PromotionResource, season_year: int, rng: RandomNumberGenerator) -> void:
	var start := GameClock.day_for(season_year, 1, 1, 1)
	var marker := ScheduledEntry.create(
		start, ScheduledEntry.Layer.ADMIN, ScheduledEntry.Visibility.HIDDEN, "season_start"
	)
	if schedule.ensure(marker) != marker:
		return

	var weeks := GameClock.WEEKS_PER_MONTH * GameClock.MONTHS_PER_YEAR
	for w in weeks:
		var week_start := start + w * GameClock.DAYS_PER_WEEK
		var ple_week := GameClock.week_of_month(week_start) == promo.ple_week
		for show in promo.shows:
			if not (ple_week and show.weekday == GameClock.DAYS_PER_WEEK):
				schedule.add(_episode_entry(promo, show, week_start + show.weekday - 1))
		if ple_week:
			schedule.add(_ple_entry(promo, week_start + GameClock.DAYS_PER_WEEK - 1))
	for t in TOURNAMENTS:
		if t["format"] == "multi_day":
			_write_tournament_rounds(schedule, promo, season_year, t)

	if SURPRISE_MODE == SurpriseMode.PREROLL_SEASON:
		# Day 0 never resolves (play starts on it), so nothing is rolled for it.
		for day in range(maxi(start, 1), start + GameClock.DAYS_PER_YEAR):
			roll_surprise(schedule, day, rng)


# Pushes the hidden monster clock for a newborn, plus one HINTED entry per hint stage.
static func write_monster_clock(
	schedule: Scheduler,
	birth_day: int,
	lifespan_days: int,
	growth_gate_age: int,
	prime_fraction: float
) -> void:
	var end_day := birth_day + lifespan_days
	_clock(schedule, end_day, "lifespan_end", ScheduledEntry.Visibility.HIDDEN)
	_clock(schedule, birth_day + ceili(lifespan_days * prime_fraction), "prime_turn", ScheduledEntry.Visibility.HIDDEN)
	if growth_gate_age > 0:
		_clock(schedule, birth_day + growth_gate_age, "growth_gate", ScheduledEntry.Visibility.HIDDEN)
	for i in HINT_STAGES.size():
		var stage: Dictionary = HINT_STAGES[i]
		var day: int = end_day - stage["lead"]
		if day > birth_day:
			_clock(schedule, day, "hint", ScheduledEntry.Visibility.HINTED, {
				"stage": i + 1, "intensity": stage["intensity"], "channels": stage["channels"].duplicate(),
			})


# The single surprise roll. Adds at most one HIDDEN surprise on day.
static func roll_surprise(schedule: Scheduler, day: int, rng: RandomNumberGenerator) -> void:
	if rng.randf() >= SURPRISE_CHANCE_PER_DAY:
		return
	var kinds := SURPRISE_HEADLINES.keys()
	var kind: String = kinds[rng.randi() % kinds.size()]
	schedule.add(ScheduledEntry.create(
		day, ScheduledEntry.Layer.SURPRISE, ScheduledEntry.Visibility.HIDDEN, kind,
		ScheduledEntry.OWNER_WORLD, {"headline": SURPRISE_HEADLINES[kind]}
	))


static func _episode_entry(promo: PromotionResource, show: ShowResource, day: int) -> ScheduledEntry:
	return ScheduledEntry.create(
		day, ScheduledEntry.Layer.TV, ScheduledEntry.Visibility.PUBLIC,
		"tv", promo.id, {"show_id": show.id, "show_name": show.display_name}
	)


static func _ple_entry(promo: PromotionResource, day: int) -> ScheduledEntry:
	var month := GameClock.month(day)
	var payload := {
		"show_name": promo.ple_name if promo.ple_name != "" else "%s PLE" % promo.display_name,
		"tier": PLE_TIER_BY_MONTH.get(month, "regular"),
	}
	var t := _tournament_in(month)
	if not t.is_empty():
		payload["tournament"] = t["format"]
		payload["tournament_name"] = TOURNAMENT_NAME % promo.display_name
	return ScheduledEntry.create(day, ScheduledEntry.Layer.PLE, ScheduledEntry.Visibility.PUBLIC, "ple", promo.id, payload)


# One PUBLIC TENTPOLE entry per round, on consecutive days ending on the PLE.
static func _write_tournament_rounds(schedule: Scheduler, promo: PromotionResource, season_year: int, t: Dictionary) -> void:
	var rounds: int = t["rounds"]
	var final_day := GameClock.day_for(season_year, t["month"], promo.ple_week, GameClock.DAYS_PER_WEEK)
	for r in range(1, rounds + 1):
		schedule.add(ScheduledEntry.create(
			final_day - rounds + r, ScheduledEntry.Layer.TENTPOLE, ScheduledEntry.Visibility.PUBLIC,
			"tournament_round", promo.id,
			{"tournament_name": TOURNAMENT_NAME % promo.display_name, "round": r, "final": r == rounds}
		))


static func _tournament_in(month: int) -> Dictionary:
	for t in TOURNAMENTS:
		if t["month"] == month:
			return t
	return {}


static func _clock(
	schedule: Scheduler, day: int, kind: String,
	visibility: ScheduledEntry.Visibility, payload: Dictionary = {}
) -> void:
	schedule.ensure(ScheduledEntry.create(
		day, ScheduledEntry.Layer.MONSTER_CLOCK, visibility, kind, ScheduledEntry.OWNER_PLAYER, payload
	))
