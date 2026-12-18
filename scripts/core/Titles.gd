class_name Titles

# ---------------------------------------------------------------------------
# Titles — the rules of each show's titles: who is eligible, who qualifies
# for a No. 1 Contender's match, and how big that match is.
# ---------------------------------------------------------------------------

# Each show's titles, in this order. positions: the card positions eligible
# for the title. The reigning midcard champion is also eligible for the
# world title.
const KINDS := {
	"midcard": {"name": "Midcard Title", "positions": ["C", "B"]},
	"world":   {"name": "World Title",   "positions": ["A", "S"]},
}

# An eligible wrestler qualifies for the No. 1 Contender's match with this
# many wins since the last PLE.
const CONTENDER_MIN_WINS := 3

# A champion's fame from every match is multiplied by this.
const CHAMPION_FAME := 1.25


static func is_eligible(kind: String, position: String, holds_midcard: bool) -> bool:
	return position in KINDS[kind]["positions"] or (kind == "world" and holds_midcard)


# A new title for show, of kind, vacant.
static func create(show: ShowResource, kind: String) -> TitleResource:
	var t := TitleResource.new()
	t.id = "%s_%s" % [show.id, kind]
	t.display_name = "%s %s" % [show.id.capitalize(), KINDS[kind]["name"]]
	t.kind = kind
	return t
