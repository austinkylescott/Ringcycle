extends RefCounted
class_name Scheduler

# ---------------------------------------------------------------------------
# Scheduler — the day-keyed calendar every timed mechanic runs on (GM.schedule).
# A multi-day entry is indexed under every day it covers.
# ---------------------------------------------------------------------------

var _next_id: int = 1
var _by_id: Dictionary = {}    # int -> ScheduledEntry
var _by_day: Dictionary = {}   # int -> Array[ScheduledEntry], kept in resolution order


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


func remove(id: int) -> void:
	var e: ScheduledEntry = _by_id.get(id)
	if e == null:
		return
	_by_id.erase(id)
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
	return _by_id.values().filter(func(e: ScheduledEntry):
		return e.owner_id == owner_id and (kind == "" or e.kind == kind)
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


func _index(e: ScheduledEntry) -> void:
	_by_id[e.id] = e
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
