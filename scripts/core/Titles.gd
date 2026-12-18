class_name Titles

# ---------------------------------------------------------------------------
# Titles — the rules of each show's titles: who is eligible, who qualifies
# for a No. 1 Contender's match, how big that match is, and which titles a
# PLE or an episode defends. ShowManager books and resolves the matches.
# ---------------------------------------------------------------------------

# Each show's titles, in this order. positions: the card positions eligible
# for the title. A reigning midcard champion is eligible for the world title
# instead of the midcard titles.
const KINDS := {
	"midcard": {"name": "Midcard Title", "positions": ["C", "B"]},
	"world":   {"name": "World Title",   "positions": ["A", "S"]},
}

# An eligible wrestler qualifies for the No. 1 Contender's match with this
# many wins since the last PLE.
const CONTENDER_MIN_WINS := 3

# A No. 1 Contender's match takes the qualifiers with the most wins, up to
# this many, and is named by its size.
const FIELD_MAX := 4
const MATCH_NAMES := {2: "singles", 3: "Triple Threat", 4: "Fatal 4-Way"}

# A champion's fame from every match is multiplied by this.
const CHAMPION_FAME := 1.25

# PLE tiers that defend every title, with or without a No. 1 Contender.
const BIG_FOUR_TIERS := ["big4", "flagship"]

# Each episode outside the PLE week defends each of its show's titles with
# this chance. A show airs 3 such episodes a cycle, so a title is defended
# on an episode about once every 4 PLE cycles.
const EPISODE_DEFENSE_CHANCE := 1.0 / 12.0

# A player who qualifies on both shows challenges on the show they worked
# more episodes of in this many days before the No. 1 Contender's match.
const SHOW_CHOICE_DAYS := 28


static func is_eligible(kind: String, position: String, holds_midcard: bool) -> bool:
	if holds_midcard:
		return kind == "world"
	return position in KINDS[kind]["positions"]


static func qualifies(kind: String, position: String, holds_midcard: bool, wins_since_ple: int) -> bool:
	return is_eligible(kind, position, holds_midcard) and wins_since_ple >= CONTENDER_MIN_WINS


# The entrants of a No. 1 Contender's match from its qualifiers, each
# [id, wins since the last PLE]: the FIELD_MAX with the most wins. A tie
# keeps the given order.
static func field(qualifiers: Array) -> Array[String]:
	var ranked: Array = []
	for i in qualifiers.size():
		ranked.append([qualifiers[i][0], qualifiers[i][1], i])
	ranked.sort_custom(func(a: Array, b: Array): return a[1] > b[1] or (a[1] == b[1] and a[2] < b[2]))
	var ids: Array[String] = []
	for q in ranked.slice(0, FIELD_MAX):
		ids.append(q[0])
	return ids


# The show whose episodes the player worked more of in the SHOW_CHOICE_DAYS
# before today. episodes_worked: [absolute_day, show_id] pairs. A tie goes to
# the first show.
static func challenge_show(shows: Array[ShowResource], episodes_worked: Array, today: int) -> ShowResource:
	var best: ShowResource = shows[0]
	var best_count := -1
	for show in shows:
		var count := episodes_worked.filter(func(ep: Array):
			return ep[1] == show.id and ep[0] >= today - SHOW_CHOICE_DAYS and ep[0] < today).size()
		if count > best_count:
			best = show
			best_count = count
	return best


# An episode in the week before its month's PLE hosts its show's No. 1
# Contender's matches.
static func is_contender_night(day: int, ple_week: int) -> bool:
	var ple_day := GameClock.day_for(GameClock.year(day), GameClock.month(day), ple_week, GameClock.DAYS_PER_WEEK)
	return day >= ple_day - GameClock.DAYS_PER_WEEK and day < ple_day


static func is_big_four(tier: String) -> bool:
	return tier in BIG_FOUR_TIERS


# "World Title match", or "Fatal 4-Way No. 1 Contender's match for the World Title".
static func match_label(title: TitleResource, kind: String, entrants: int) -> String:
	if kind == "title":
		return "%s match" % title.display_name
	var size := "" if entrants == 2 else "%s " % MATCH_NAMES[entrants]
	return "%sNo. 1 Contender's match for the %s" % [size, title.display_name]


# A new title for show, of kind, vacant.
static func create(show: ShowResource, kind: String) -> TitleResource:
	var t := TitleResource.new()
	t.id = "%s_%s" % [show.id, kind]
	t.display_name = "%s %s" % [show.id.capitalize(), KINDS[kind]["name"]]
	t.kind = kind
	return t
