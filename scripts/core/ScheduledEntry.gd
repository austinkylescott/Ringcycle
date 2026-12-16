extends RefCounted
class_name ScheduledEntry

# ---------------------------------------------------------------------------
# One thing on the calendar. Owned by a Scheduler, which assigns the id.
# payload must stay JSON-safe (no Objects) because it is saved as-is.
# ---------------------------------------------------------------------------

# Declaration order is the resolution order inside a day (see Scheduler.entries_on).
enum Layer { TV, PLE, TENTPOLE, TOUR, SURPRISE, MONSTER_CLOCK, ADMIN }

# PUBLIC is always on the player's calendar, HINTED appears once its day
# arrives, HIDDEN never appears.
enum Visibility { PUBLIC, HINTED, HIDDEN }

const OWNER_WORLD  := ""
const OWNER_PLAYER := "player"   # whichever monster the player currently raises

var id: int = 0
var absolute_day: int = 0
var length_days: int = 1
var layer: Layer = Layer.ADMIN
var visibility: Visibility = Visibility.HIDDEN
var kind: String = ""
var owner_id: String = OWNER_WORLD
var payload: Dictionary = {}


static func create(
	day: int,
	layer_: Layer,
	visibility_: Visibility,
	kind_: String,
	owner: String = OWNER_WORLD,
	payload_: Dictionary = {},
	length: int = 1
) -> ScheduledEntry:
	var e := ScheduledEntry.new()
	e.absolute_day = day
	e.layer        = layer_
	e.visibility   = visibility_
	e.kind         = kind_
	e.owner_id     = owner
	e.payload      = payload_
	e.length_days  = length
	return e


func last_day() -> int:
	return absolute_day + length_days - 1


func covers(day: int) -> bool:
	return day >= absolute_day and day <= last_day()


# Tours hold the owner for their whole span; nothing else does yet.
func locks() -> bool:
	return layer == Layer.TOUR


func to_dict() -> Dictionary:
	return {
		"id":           id,
		"absolute_day": absolute_day,
		"length_days":  length_days,
		"layer":        layer,
		"visibility":   visibility,
		"kind":         kind,
		"owner_id":     owner_id,
		"payload":      payload.duplicate(true),
	}


static func from_dict(d: Dictionary) -> ScheduledEntry:
	var e := create(
		int(d["absolute_day"]), int(d["layer"]) as Layer, int(d["visibility"]) as Visibility,
		d["kind"], d["owner_id"], (d["payload"] as Dictionary).duplicate(true), int(d["length_days"])
	)
	e.id = int(d["id"])
	return e
