class_name CardPosition

# ---------------------------------------------------------------------------
# CardPosition — where a wrestler stands on the promotion's card, and the
# push rule that moves them up it. The letter key (E to S) is internal; the
# player only ever sees the name.
# ---------------------------------------------------------------------------

const ORDER := ["E", "D", "C", "B", "A", "S"]

# fame: the fame a push into this position needs.
# prestige: multiplies the fame a show pays a wrestler at this position.
const TABLE := {
	"E": {"name": "Opener",        "fame": 0,  "prestige": 0.5},
	"D": {"name": "Undercard",     "fame": 20, "prestige": 0.75},
	"C": {"name": "Midcard",       "fame": 40, "prestige": 1.0},
	"B": {"name": "Upper midcard", "fame": 55, "prestige": 1.25},
	"A": {"name": "Main event",    "fame": 70, "prestige": 1.5},
	"S": {"name": "Headliner",     "fame": 85, "prestige": 2.0},
}

# A push also needs this many wins, and more wins than losses, since the last.
const PUSH_MIN_WINS := 5


static func display_name(key: String) -> String:
	return TABLE[key]["name"]


static func prestige(key: String) -> float:
	return TABLE[key]["prestige"]


# The position one up the card, or "" at the top.
static func next(key: String) -> String:
	var i := ORDER.find(key)
	return ORDER[i + 1] if i < ORDER.size() - 1 else ""


# The push rule, the same for the player and NPCs: the next position's fame,
# plus PUSH_MIN_WINS wins and a winning record since the last push.
static func push_due(key: String, fame: int, wins_since_push: int, losses_since_push: int) -> bool:
	var to := next(key)
	return to != "" and fame >= TABLE[to]["fame"] \
		and wins_since_push >= PUSH_MIN_WINS and wins_since_push > losses_since_push
