extends SceneTree

const PLAYER := ScheduledEntry.OWNER_PLAYER
const DAYS := 7

func _initialize() -> void:
	var spans := []
	var prior := [null]
	var ends := [null]
	for first in range(1, DAYS + 1):
		for owner in [PLAYER, "rival"]:
			ends.append([owner, first])
		for last in range(first, DAYS + 1):
			var days := range(first, last + 1)
			spans.append(days)
			for owner in [PLAYER, "rival"]:
				prior.append([owner, days])
	var count := 0
	for existing in prior:
		for clock in ends:
			for days in spans:
				for reload in [false, true]:
					if not check(existing, clock, days, reload):
						print("FAIL prior=%s lifespan_end=%s request=%s reload=%s" % [
							existing, clock, days, reload])
						quit(1)
						return
					count += 1
	print("PASS %d booking cases" % count)
	quit()

func tour(owner: String, days: Array) -> ScheduledEntry:
	return ScheduledEntry.create(days[0], ScheduledEntry.Layer.TOUR,
		ScheduledEntry.Visibility.PUBLIC, "tour", owner, {}, days.size())

func check(existing, clock, days: Array, reload: bool) -> bool:
	var s := Scheduler.new()
	var expected := []
	if existing != null:
		s.add(tour(existing[0], existing[1]))
		if existing[0] == PLAYER:
			for day in days:
				if day in existing[1]:
					expected.append("no_overlap")
					break
	if clock != null:
		s.add(ScheduledEntry.create(clock[1], ScheduledEntry.Layer.MONSTER_CLOCK,
			ScheduledEntry.Visibility.HIDDEN, "lifespan_end", clock[0]))
		if clock[0] == PLAYER and clock[1] in days:
			expected.append("within_lifespan")
	if reload:
		s = Scheduler.from_dict(JSON.parse_string(JSON.stringify(s.to_dict())))
	var before := s.to_dict()
	var request := tour(PLAYER, days)
	var blocked: Array = s.book(request)["blocked"]
	blocked.sort()
	if blocked != expected:
		print("Expected blocks %s, got %s" % [expected, blocked])
		return false
	if not expected.is_empty():
		if request.id != 0 or s.to_dict() != before:
			print("Refusal changed the request ID or saved calendar")
			return false
	else:
		if request.id != before.next_id or not s.has(request.id):
			print("Accepted tour missing or assigned wrong ID")
			return false
	for day in range(1, DAYS + 1):
		var wanted := 1 if expected.is_empty() and day in days else 0
		if s.entries_on(day).count(request) != wanted:
			print("Wrong request membership on day %d" % day)
			return false
	return true
