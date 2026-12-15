class_name ScheduleWriters

# ---------------------------------------------------------------------------
# ScheduleWriters — everything that puts entries on GM.schedule.
# Each writer is idempotent: running it twice for the same input writes nothing new.
# ---------------------------------------------------------------------------

# PENDING OPERATOR DECISION: how far ahead of a hidden death the hint lands.
const HINT_LEAD_DAYS := 28

# PENDING OPERATOR DECISION: the hint fiction. Placeholder text only.
const HINT_PLACEHOLDER_TEXT := "[hint placeholder] Your wrestler seems slower to recover lately."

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


# Writes one season of PUBLIC TV and PLE entries for every promotion.
# TV runs on show_day each week, and also on day 7 for two-show promotions.
# The PLE runs on day 7 of ple_week and takes that day's TV slot.
static func write_season(schedule: Scheduler, promotions: Array, season_year: int, rng: RandomNumberGenerator) -> void:
	var start := GameClock.day_for(season_year, 1, 1, 1)
	var marker := ScheduledEntry.create(
		start, ScheduledEntry.Layer.ADMIN, ScheduledEntry.Visibility.HIDDEN, "season_start"
	)
	if schedule.ensure(marker) != marker:
		return

	var weeks := GameClock.WEEKS_PER_MONTH * GameClock.MONTHS_PER_YEAR
	for promo in promotions:
		for w in weeks:
			var week_start := start + w * GameClock.DAYS_PER_WEEK
			var slots := _show_slots(promo, GameClock.week_of_month(week_start))
			for dow in slots:
				schedule.add(_show_entry(promo, week_start + dow - 1, slots[dow]))

	if SURPRISE_MODE == SurpriseMode.PREROLL_SEASON:
		# Day 0 never resolves (play starts on it), so nothing is rolled for it.
		for day in range(maxi(start, 1), start + GameClock.DAYS_PER_YEAR):
			roll_surprise(schedule, day, rng)


# Pushes the hidden monster clock for a newborn, plus its hints.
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
	_clock(schedule, maxi(birth_day + 1, end_day - HINT_LEAD_DAYS), "hint", ScheduledEntry.Visibility.HINTED,
		{"text": HINT_PLACEHOLDER_TEXT})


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


# day-of-week -> "tv" | "ple" for one week of a promotion's schedule.
static func _show_slots(promo: PromotionResource, week_of_month: int) -> Dictionary:
	var slots := {promo.show_day: "tv"}
	if promo.weekly_show_count >= 2:
		slots[GameClock.DAYS_PER_WEEK] = "tv"
	if week_of_month == promo.ple_week:
		slots[GameClock.DAYS_PER_WEEK] = "ple"
	return slots


static func _show_entry(promo: PromotionResource, day: int, kind: String) -> ScheduledEntry:
	var is_ple := kind == "ple"
	var show_name := promo.display_name
	if is_ple:
		show_name = promo.ple_name if promo.ple_name != "" else "%s PLE" % promo.display_name
	return ScheduledEntry.create(
		day,
		ScheduledEntry.Layer.PLE if is_ple else ScheduledEntry.Layer.TV,
		ScheduledEntry.Visibility.PUBLIC,
		kind, promo.id, {"show_name": show_name}
	)


static func _clock(
	schedule: Scheduler, day: int, kind: String,
	visibility: ScheduledEntry.Visibility, payload: Dictionary = {}
) -> void:
	schedule.ensure(ScheduledEntry.create(
		day, ScheduledEntry.Layer.MONSTER_CLOCK, visibility, kind, ScheduledEntry.OWNER_PLAYER, payload
	))
