extends RefCounted
class_name Scheduler

# ---------------------------------------------------------------------------
# Scheduler — the day-keyed calendar every timed mechanic runs on (GM.schedule).
# A multi-day entry is indexed under every day it covers.
# ---------------------------------------------------------------------------

# Free days an owner should have between two locking entries (tours).
const REST_DAYS_AFTER_TOUR := 3

# BLOCK refuses a booking. WARN books it and reports the rule to the caller.
enum Severity { BLOCK, WARN }

var _next_id: int = 1
var _by_id: Dictionary = {}    # int -> ScheduledEntry
var _by_day: Dictionary = {}   # int -> Array[ScheduledEntry], kept in resolution order
var _by_owner: Dictionary = {} # owner_id -> {id: ScheduledEntry}, in insertion order

# Booking rules. check(entry, ctx) returns true when the entry passes.
# ctx: {"contracted_promotion_id": String} — the promotion whose shows the player works.
# Resting and working a show are the player's daily choice, so those rules only warn.
var _rules: Array[Dictionary] = [
	{"name": "no_overlap",            "severity": Severity.BLOCK, "check": _passes_no_overlap},
	{"name": "rest_gap",              "severity": Severity.WARN,  "check": _passes_rest_gap},
	{"name": "overlaps_booked_shows", "severity": Severity.WARN,  "check": _passes_no_booked_shows},
	{"name": "within_lifespan",       "severity": Severity.BLOCK, "check": _passes_within_lifespan},
]


# Raw insert. Assigns and returns the id.
func add(e: ScheduledEntry) -> int:
	e.id = _next_id
	_next_id += 1
	_index(e)
	return e.id


# Adds e unless an entry with the same day, kind and owner exists; returns
# whichever entry is on the calendar. Writers use this so re-running them
# writes nothing new.
func ensure(e: ScheduledEntry) -> ScheduledEntry:
	for other in _by_day.get(e.absolute_day, []):
		if other.absolute_day == e.absolute_day and other.kind == e.kind and other.owner_id == e.owner_id:
			return other
	add(e)
	return e


# Names of the rules e breaks, split by severity: {"blocked": [...], "warnings": [...]}.
# An empty "blocked" list means it can be booked.
func validate(e: ScheduledEntry, ctx: Dictionary = {}) -> Dictionary:
	var blocked: Array[String] = []
	var warnings: Array[String] = []
	for rule in _rules:
		if not rule["check"].call(e, ctx):
			(blocked if rule["severity"] == Severity.BLOCK else warnings).append(rule["name"])
	return {"blocked": blocked, "warnings": warnings}


# validate, then add unless a BLOCK rule fails. Returns validate's result.
func book(e: ScheduledEntry, ctx: Dictionary = {}) -> Dictionary:
	var result := validate(e, ctx)
	if result["blocked"].is_empty():
		add(e)
	return result


# Removes every entry of owner_id that is not wholly before from_day, and
# returns them. Used when a wrestler dies or retires.
func cancel_owner_from(owner_id: String, from_day: int) -> Array:
	var doomed := entries_for(owner_id).filter(func(e: ScheduledEntry): return e.last_day() >= from_day)
	for e in doomed:
		remove(e.id)
	return doomed


# Removes every entry that ended before day: past entries never fire again.
# A tour stays REST_DAYS_AFTER_TOUR days longer, because rest_gap reads it.
func prune_before(day: int) -> void:
	for e: ScheduledEntry in _by_id.values():
		var needed_until := e.last_day() + (REST_DAYS_AFTER_TOUR if e.locks() else 0)
		if needed_until < day:
			remove(e.id)


func remove(id: int) -> void:
	var e: ScheduledEntry = _by_id.get(id)
	if e == null:
		return
	_by_id.erase(id)
	var owned: Dictionary = _by_owner[e.owner_id]
	owned.erase(id)
	if owned.is_empty():
		_by_owner.erase(e.owner_id)
	for day in range(e.absolute_day, e.last_day() + 1):
		var list: Array = _by_day[day]
		list.erase(e)
		if list.is_empty():
			_by_day.erase(day)


func has(id: int) -> bool:
	return _by_id.has(id)


# Entries covering day, in resolution order: Layer declaration order, then id.
func entries_on(day: int) -> Array:
	return _by_day.get(day, []).duplicate()


func entries_for(owner_id: String, kind: String = "") -> Array:
	return _by_owner.get(owner_id, {}).values().filter(func(e: ScheduledEntry):
		return kind == "" or e.kind == kind
	)


# The TV or PLE entry a promotion runs on day, or null.
func show_on(day: int, promotion_id: String) -> ScheduledEntry:
	for e in _by_day.get(day, []):
		if e.owner_id == promotion_id and e.layer in [ScheduledEntry.Layer.TV, ScheduledEntry.Layer.PLE]:
			return e
	return null


# The player's calendar for [from_day, to_day] as seen on today. A filter on
# visibility only: HIDDEN never shows, HINTED shows once its day has come.
func player_view(from_day: int, to_day: int, today: int) -> Array:
	var seen := {}
	var out: Array = []
	for day in range(from_day, to_day + 1):
		for e in _by_day.get(day, []):
			if not seen.has(e.id) and _visible_on(e, today):
				seen[e.id] = true
				out.append(e)
	return out


func to_dict() -> Dictionary:
	var entries: Array = []
	for e in _by_id.values():
		entries.append(e.to_dict())
	return {"next_id": _next_id, "entries": entries}


static func from_dict(d: Dictionary) -> Scheduler:
	var s := Scheduler.new()
	s._next_id = int(d["next_id"])
	for ed in d["entries"]:
		s._index(ScheduledEntry.from_dict(ed))
	return s


func _locking_entries_of(owner_id: String, except: ScheduledEntry) -> Array:
	return entries_for(owner_id).filter(func(o: ScheduledEntry): return o != except and o.locks())


func _passes_no_overlap(e: ScheduledEntry, _ctx: Dictionary) -> bool:
	if not e.locks():
		return true
	for o in _locking_entries_of(e.owner_id, e):
		if e.absolute_day <= o.last_day() and o.absolute_day <= e.last_day():
			return false
	return true


func _passes_rest_gap(e: ScheduledEntry, _ctx: Dictionary) -> bool:
	if not e.locks():
		return true
	for o in _locking_entries_of(e.owner_id, e):
		var gap := maxi(e.absolute_day - o.last_day(), o.absolute_day - e.last_day()) - 1
		if gap >= 0 and gap < REST_DAYS_AFTER_TOUR:
			return false
	return true


func _passes_no_booked_shows(e: ScheduledEntry, ctx: Dictionary) -> bool:
	var promo_id: String = ctx.get("contracted_promotion_id", "")
	if not e.locks() or e.owner_id != ScheduledEntry.OWNER_PLAYER or promo_id == "":
		return true
	for day in range(e.absolute_day, e.last_day() + 1):
		if show_on(day, promo_id) != null:
			return false
	return true


# The entry must end before the first lifespan_end of its owner on or after its start.
func _passes_within_lifespan(e: ScheduledEntry, _ctx: Dictionary) -> bool:
	if not e.locks():
		return true
	for end in entries_for(e.owner_id, "lifespan_end"):
		if end.absolute_day >= e.absolute_day and e.last_day() >= end.absolute_day:
			return false
	return true


func _index(e: ScheduledEntry) -> void:
	_by_id[e.id] = e
	_by_owner.get_or_add(e.owner_id, {})[e.id] = e
	for day in range(e.absolute_day, e.last_day() + 1):
		var list: Array = _by_day.get_or_add(day, [])
		list.append(e)
		list.sort_custom(_resolves_before)


static func _resolves_before(a: ScheduledEntry, b: ScheduledEntry) -> bool:
	if a.layer != b.layer:
		return a.layer < b.layer
	return a.id < b.id


static func _visible_on(e: ScheduledEntry, today: int) -> bool:
	match e.visibility:
		ScheduledEntry.Visibility.PUBLIC: return true
		ScheduledEntry.Visibility.HINTED: return e.absolute_day <= today
	return false
