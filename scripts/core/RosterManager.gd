extends Node
class_name RosterManager

# ---------------------------------------------------------------------------
# RosterManager — autoload alias "RM"
#
# Owns all NPCs and the one Promotion in the game world. Responsible for:
#   - Generating the initial world roster at game start
#   - Aging all NPCs on the day tick (called by GameManager.advance_day)
#   - Dealing NPCs to the home casts of its shows
#   - Replacing dead anchors with fresh generated NPCs on the same home show
#   - Pushing career NPCs up the card by the same rule as the player
#   - Providing query API for ShowManager and UI systems
#
# Add to project.godot autoloads:
#   RM="*res://scripts/core/RosterManager.gd"
#
# Depends on: SR (SpeciesRegistry), PersonalityDefs, StatDefs, CardPosition
#
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# World configuration
# Tunable constants for roster density per card position.
# ---------------------------------------------------------------------------

# How many anchor NPCs exist per card position at all times.
const ANCHORS_PER_RANK := 2

# How many career NPCs start per card position.
const CAREER_PER_RANK := 4

# How many transient NPC slots exist per card position.
# Filled on demand by ShowManager when a program needs a new face.
const TRANSIENT_SLOTS_PER_RANK := 2

# The promotion's weekly shows, in the order NPCs are dealt to them. The
# count is data: a third show is one more row.
const SHOWS := [
	{"id": "clash",    "name": "Tuesday Clash",   "weekday": 2},
	{"id": "uprising", "name": "Friday Uprising", "weekday": 5},
]

# Stat floor and ceiling per rank tier.
# NPCs are generated with stats in this range.
const RANK_STAT_RANGES := {
	"E": { "min": 20,  "max": 80  },
	"D": { "min": 60,  "max": 140 },
	"C": { "min": 120, "max": 220 },
	"B": { "min": 180, "max": 320 },
	"A": { "min": 280, "max": 450 },
	"S": { "min": 400, "max": 600 },
}

# Fame floor per rank — NPCs arrive already having some notoriety.
const RANK_FAME_FLOOR := {
	"E": 0,  "D": 10, "C": 25,
	"B": 40, "A": 60, "S": 75,
}

# Lifespan range in days per rank tier.
# Higher ranked NPCs tend to be veterans — shorter remaining lifespan.
const RANK_LIFESPAN_RANGES := {
	"E": { "min": 365,  "max": 2190 },
	"D": { "min": 365,  "max": 2190 },
	"C": { "min": 547,  "max": 2555 },
	"B": { "min": 730,  "max": 2920 },
	"A": { "min": 365,  "max": 2190 },
	"S": { "min": 180,  "max": 1095 },
}

# ---------------------------------------------------------------------------
# NPC id counter — incremented for every NPC ever created this session.
# ---------------------------------------------------------------------------
var _npc_counter: int = 0

# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

# All living NPCs. id -> NPCResource
var _npcs: Dictionary = {}

# The one promotion. Every NPC is on its card.
var _promotion: PromotionResource

# Anchor slot registry — rank -> Array[npc_id]
# Always kept at ANCHORS_PER_RANK length by replacing dead anchors.
var _anchors: Dictionary = {}

# Signals
signal npc_died(npc: NPCResource)
signal npc_pushed(npc: NPCResource, old_rank: String, new_rank: String)
signal anchor_replaced(old_npc: NPCResource, new_npc: NPCResource, rank: String)


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

# Called by GM.new_game(), which runs from GM._ready before this node is in
# the tree, so the world exists before any scene reads it.
func reset_world() -> void:
	_npc_counter = 0
	_npcs.clear()
	_anchors.clear()
	_generate_world()
	print("[RosterManager] World generated: %d NPCs in %s" % [_npcs.size(), _promotion.display_name])


func save_state() -> Dictionary:
	return {
		"npc_counter": _npc_counter,
		"npcs":        SaveCodec.encode(_npcs),
		"promotion":   SaveCodec.encode(_promotion),
		"anchors":     SaveCodec.encode(_anchors),
	}


func load_state(d: Dictionary) -> void:
	_npc_counter = d["npc_counter"]
	_npcs        = SaveCodec.decode(d["npcs"])
	_promotion   = SaveCodec.decode(d["promotion"])
	_anchors     = SaveCodec.decode(d["anchors"])


func _generate_world() -> void:
	_promotion = _generate_promotion()
	var shows := _promotion.shows

	# Anchors and career NPCs at each card position, each kind dealt in turn
	# across the shows so every show has the same cast at every position.
	for rank in CardPosition.ORDER:
		_anchors[rank] = []

		# Anchors
		for i in range(ANCHORS_PER_RANK):
			var npc: NPCResource = _generate_npc(rank, "anchor")
			_register_npc(npc, shows[i % shows.size()])
			_anchors[rank].append(npc.id)

		# Career NPCs
		for i in range(CAREER_PER_RANK):
			var npc: NPCResource = _generate_npc(rank, "career")
			_register_npc(npc, shows[i % shows.size()])

	# NPCs hold every title at the start: each goes to the strongest eligible
	# wrestler on its show's cast.
	for show in shows:
		for title in show.titles:
			var eligible := show.cast_ids.map(get_npc).filter(func(n: NPCResource):
				return Titles.is_eligible(title.kind, n.rank, false))
			eligible.sort_custom(func(a: NPCResource, b: NPCResource): return a.get_combat_score() > b.get_combat_score())
			title.champion_id = eligible[0].id


# ---------------------------------------------------------------------------
# Day tick — called by GameManager.advance_day()
# ---------------------------------------------------------------------------

func tick_day() -> void:
	var dead_ids: Array[String] = []

	for npc_id in _npcs.keys():
		var npc: NPCResource = _npcs[npc_id]
		npc.age_one_day()
		if npc.is_dead():
			dead_ids.append(npc_id)

	for npc_id in dead_ids:
		_handle_npc_death(npc_id)

	_promotion.tick_title_reigns()


# ---------------------------------------------------------------------------
# Week tick — called by CalendarSystem / CareerSimulator on week boundary
# ---------------------------------------------------------------------------

func tick_week() -> void:
	# Decay all relationships between NPCs (player relationships
	# are decayed by ShowManager after each show)
	for npc in _npcs.values():
		for rel in npc.relationships.values():
			rel.tick_decay(GM.absolute_week())

	# Anchors hold their card position and transients come and go: only
	# career NPCs are pushed.
	for npc in _npcs.values():
		if npc.category == "career":
			_check_npc_push(npc)


# ---------------------------------------------------------------------------
# NPC death handling
# ---------------------------------------------------------------------------

func _handle_npc_death(npc_id: String) -> void:
	var npc: NPCResource = _npcs[npc_id]
	var home := _promotion.home_show(npc_id)

	_promotion.release_npc(npc_id)
	_promotion.vacate(npc_id)

	emit_signal("npc_died", npc)

	# If this was an anchor, replace it immediately, on the same home show
	if npc.category == "anchor":
		_replace_anchor(npc, home)

	# Remove from registry last
	_npcs.erase(npc_id)


func _replace_anchor(dead_npc: NPCResource, home: ShowResource) -> void:
	var rank := dead_npc.rank
	var new_npc := _generate_npc(rank, "anchor")
	_register_npc(new_npc, home)

	# Update anchor slot
	var slot_idx: int = _anchors[rank].find(dead_npc.id)
	if slot_idx >= 0:
		_anchors[rank][slot_idx] = new_npc.id

	emit_signal("anchor_replaced", dead_npc, new_npc, rank)
	print("[RosterManager] Anchor replaced at %s rank: %s → %s" % [
		rank, dead_npc.display_name, new_npc.display_name
	])


# ---------------------------------------------------------------------------
# NPC push
# ---------------------------------------------------------------------------

# The player's rule (CardPosition.push_due). The NPC stays on the same
# roster: only its card position changes.
func _check_npc_push(npc: NPCResource) -> void:
	if not CardPosition.push_due(npc.rank, npc.fame, npc.wins_since_push, npc.losses_since_push):
		return
	var old_rank := npc.rank
	var new_rank := CardPosition.next(old_rank)
	npc.rank = new_rank
	npc.wins_since_push = 0
	npc.losses_since_push = 0
	# Stat boost on a push — they're now competing at a higher level
	_apply_push_stat_boost(npc, new_rank)
	emit_signal("npc_pushed", npc, old_rank, new_rank)
	print("[RosterManager] %s pushed from %s to %s" % [
		npc.display_name, old_rank, new_rank
	])


func _apply_push_stat_boost(npc: NPCResource, new_rank: String) -> void:
	# Small boost to bring stats closer to the new rank's floor
	var range_data: Dictionary = RANK_STAT_RANGES[new_rank]
	var floor: int = range_data["min"]
	for stat in StatDefs.CORE:
		var current := int(npc.get_stat(stat))
		if current < floor:
			npc.set_stat(stat, float(floor + GM.rng.randi_range(0, 10)))


# ---------------------------------------------------------------------------
# NPC generation
# ---------------------------------------------------------------------------

func _generate_npc(rank: String, category: String) -> NPCResource:
	var npc       := NPCResource.new()
	npc.id         = _next_npc_id()
	npc.category   = category
	npc.rank       = rank
	npc.stage      = "Rookie"  # All generated NPCs start as Rookies stat-wise

	# Pick a random species for flavour
	var all_species := SR.get_all_species()
	var rookie_species := all_species.filter(
		func(s: WrestlerSpeciesResource): return s.stage == "Rookie"
	)
	if not rookie_species.is_empty():
		var species: WrestlerSpeciesResource = rookie_species[GM.rng.randi() % rookie_species.size()]
		npc.species_id    = species.id
		npc.display_name  = _generate_npc_name(species.display_name, rank)
	else:
		npc.display_name  = _generate_npc_name("", rank)
		npc.species_id    = ""

	# Stats — random within rank range
	var range_data: Dictionary = RANK_STAT_RANGES[rank]
	var stat_min: int = range_data["min"]
	var stat_max: int = range_data["max"]

	for stat in StatDefs.CORE:
		npc.set_stat(stat, float(GM.rng.randi_range(stat_min, stat_max)))

	# Support stats
	npc.set_stat("fatigue", 0.0)
	npc.set_stat("morale",  float(GM.rng.randi_range(40, 80)))
	npc.set_stat("fame",    float(RANK_FAME_FLOOR[rank] + GM.rng.randi_range(0, 20)))

	# Personality
	var personalities := PersonalityDefs.all_ids().filter(func(p): return p != "legendary")
	npc.personality = personalities[GM.rng.randi() % personalities.size()]

	# Lifespan
	var lifespan_range: Dictionary = RANK_LIFESPAN_RANGES[rank]
	npc.lifespan_days = GM.rng.randi_range(lifespan_range["min"], lifespan_range["max"])
	npc.days_lived    = 0

	# Anchors start mid-career — they've been around a while
	if category == "anchor":
		var age := GM.rng.randi_range(180, 730)
		npc.days_lived    = age
		npc.lifespan_days = max(180, npc.lifespan_days - age)
		npc.wins          = GM.rng.randi_range(10, 60)
		npc.losses        = GM.rng.randi_range(5, 40)

	return npc


func _register_npc(npc: NPCResource, home: ShowResource) -> void:
	_npcs[npc.id] = npc
	if _promotion.sign_npc(npc.id, home):
		npc.promotion_id = _promotion.id


# ---------------------------------------------------------------------------
# Transient NPC generation
# Called by ShowManager when a program needs a fresh opponent.
# ---------------------------------------------------------------------------

# A transient joins home's cast; on a PLE (home null), the first show's.
func generate_transient_opponent(rank: String, home: ShowResource) -> NPCResource:
	var npc: NPCResource = _generate_npc(rank, "transient")
	_register_npc(npc, home if home != null else _promotion.shows[0])
	return npc


# ---------------------------------------------------------------------------
# Promotion generation
# ---------------------------------------------------------------------------

func _generate_promotion() -> PromotionResource:
	var promo          := PromotionResource.new()
	promo.id            = "promo_001"
	promo.roster_cap    = CardPosition.ORDER.size() * (ANCHORS_PER_RANK + CAREER_PER_RANK + TRANSIENT_SLOTS_PER_RANK)
	promo.ple_week      = 4
	for s in SHOWS:
		var show := ShowResource.new()
		show.id           = s["id"]
		show.display_name = s["name"]
		show.weekday      = s["weekday"]
		for kind in Titles.KINDS:
			show.titles.append(Titles.create(show, kind))
		promo.shows.append(show)

	# Generate name and show names
	var names := _promotion_names()
	promo.display_name  = names["full"]
	promo.short_name    = names["short"]
	promo.ple_name      = names["ple"]

	return promo


# ---------------------------------------------------------------------------
# Name generation
# Procedural promotion and NPC names — placeholder quality for Phase 1.
# Replace with a richer name table in Phase 2.
# ---------------------------------------------------------------------------

const PROMOTION_PREFIXES := [
	"Irongate", "Steelchain", "Thunderdome", "Crimson", "Vortex",
	"Apex", "Nexus", "Pinnacle", "Sovereign", "Eclipse",
]

const PROMOTION_SUFFIXES := [
	"Wrestling", "Combat", "Championship Wrestling", "Fight League",
	"Pro Wrestling", "Athletic", "Grappling Alliance",
]

const PROMOTION_PLE_NAMES := [
	"Reckoning", "Supremacy", "Battleground", "Collision",
	"Final Hour", "Ascension", "Dominion", "Reckoning Night",
]

const NPC_GIVEN_NAMES := [
	"Rex", "Grim", "Stone", "Blaze", "Iron", "Duke", "Sable",
	"Vex", "Kade", "Rook", "Flint", "Bolt", "Crane", "Wolf",
	"Ash", "Dusk", "Raze", "Pike", "Thorn", "Brax",
]

const NPC_SURNAMES := [
	"Harrow", "Dread", "Vale", "Cross", "Storm", "Morrow",
	"Slade", "Kane", "Ford", "Black", "Drake", "Stone",
	"Vane", "Colt", "Rush", "Hart", "Steele", "Graves",
]


func _promotion_names() -> Dictionary:
	var prefix: String = PROMOTION_PREFIXES[GM.rng.randi() % PROMOTION_PREFIXES.size()]
	var suffix: String = PROMOTION_SUFFIXES[GM.rng.randi() % PROMOTION_SUFFIXES.size()]
	var ple: String    = PROMOTION_PLE_NAMES[GM.rng.randi() % PROMOTION_PLE_NAMES.size()]

	var full  := "%s %s" % [prefix, suffix]
	# Initials: "Steelchain Championship Wrestling" -> "SCW".
	var short := ""
	for word in full.split(" "):
		short += word[0]

	return {
		"full":  full,
		"short": short,
		"ple":   "%s %s" % [prefix, ple],
	}


func _generate_npc_name(species_name: String, _rank: String) -> String:
	var given:   String = NPC_GIVEN_NAMES[GM.rng.randi() % NPC_GIVEN_NAMES.size()]
	var surname: String = NPC_SURNAMES[GM.rng.randi() % NPC_SURNAMES.size()]

	# Occasionally use the species name as a nickname
	if species_name != "" and GM.rng.randf() < 0.3:
		return '"%s" %s %s' % [species_name, given, surname]

	return "%s %s" % [given, surname]


func _next_npc_id() -> String:
	_npc_counter += 1
	return "npc_%04d" % _npc_counter


# ---------------------------------------------------------------------------
# Query API — used by ShowManager and UI
# ---------------------------------------------------------------------------

# Returns an NPC by id, or null.
func get_npc(npc_id: String) -> NPCResource:
	return _npcs.get(npc_id, null)


# Returns all living NPCs.
func get_all_npcs() -> Array:
	return _npcs.values()


# Returns all NPCs at a given rank.
func get_npcs_at_rank(rank: String) -> Array:
	return _npcs.values().filter(func(n: NPCResource): return n.rank == rank)


# Returns all NPCs in a given promotion.
func get_npcs_in_promotion(promo_id: String) -> Array:
	return _npcs.values().filter(func(n: NPCResource): return n.promotion_id == promo_id)


# The one promotion. The player is under contract to it from day one.
func promotion() -> PromotionResource:
	return _promotion


# Returns the anchor NPCs for a given rank.
func get_anchors_for_rank(rank: String) -> Array:
	var anchor_ids: Array = _anchors.get(rank, [])
	var result: Array = []
	for npc_id in anchor_ids:
		var npc := get_npc(npc_id)
		if npc != null:
			result.append(npc)
	return result


# The NPCs at a card position on show's home cast, or on every cast when
# show is null (a PLE is promotion-wide).
func get_cast(show: ShowResource, rank: String) -> Array:
	if show == null:
		return get_npcs_at_rank(rank)
	return show.cast_ids.map(func(id: String): return _npcs[id]).filter(
		func(n: NPCResource): return n.rank == rank
	)
