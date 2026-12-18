class_name CardPosition

# ---------------------------------------------------------------------------
# CardPosition — where a wrestler stands on the promotion's card. The letter
# key (E to S) is internal; the player only ever sees the name.
# ---------------------------------------------------------------------------

const ORDER := ["E", "D", "C", "B", "A", "S"]

# fame: the fame a wrestler needs to stand at this position.
# prestige: multiplies the fame a show pays a wrestler at this position.
const TABLE := {
	"E": {"name": "Opener",        "fame": 0,  "prestige": 0.5},
	"D": {"name": "Undercard",     "fame": 20, "prestige": 0.75},
	"C": {"name": "Midcard",       "fame": 40, "prestige": 1.0},
	"B": {"name": "Upper midcard", "fame": 55, "prestige": 1.25},
	"A": {"name": "Main event",    "fame": 70, "prestige": 1.5},
	"S": {"name": "Headliner",     "fame": 85, "prestige": 2.0},
}


static func display_name(key: String) -> String:
	return TABLE[key]["name"]


static func prestige(key: String) -> float:
	return TABLE[key]["prestige"]


