extends Resource
class_name PromotionResource

# ---------------------------------------------------------------------------
# PromotionResource — one wrestling promotion / company.
#
# The world holds exactly one, generated at game start. The player is under
# contract to it from day one and works its shows and PLEs. A wrestler's
# standing on its card is their card position (see CardPosition).
#
# The booker is an NPC id — the behind-the-scenes relationship contact.
# Keeping the booker happy affects card placement and championship access.
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------
@export var id: String = ""              # unique, e.g. "promo_001"
@export var display_name: String = ""    # e.g. "Irongate Wrestling"
@export var short_name: String = ""      # e.g. "IGW" — used in headlines


# ---------------------------------------------------------------------------
# Roster
# Array of NPC ids signed to this promotion.
# The player is not listed here: they are under contract from day one.
# ---------------------------------------------------------------------------
@export var roster_ids: Array[String] = []

# Maximum roster size before the promotion stops signing new talent.
@export var roster_cap: int = 12

# Booker NPC id. Empty = no active booker (promotion is in chaos).
@export var booker_npc_id: String = ""


# ---------------------------------------------------------------------------
# Show schedule
# The promotion runs its weekly shows (each with a weekday and a home cast)
# and one monthly PLE.
#
# ple_week: which week of the month the PLE falls on (1–4)
# ple_name: display name for the monthly PLE
# ---------------------------------------------------------------------------
@export var shows: Array[ShowResource] = []
@export var ple_week: int    = 4   # last week of month by default
@export var ple_name: String = ""  # e.g. "Night of Champions"


# ---------------------------------------------------------------------------
# Championships
# Array of ChampionshipRecord — defined inline here for Phase 1 simplicity.
# Promoted to its own resource in Phase 2 if needed.
# ---------------------------------------------------------------------------

class ChampionshipRecord:
	var id: String          = ""   # e.g. "igw_heavyweight"
	var display_name: String = ""  # e.g. "IGW Heavyweight Championship"
	var champion_id: String  = ""  # NPC id or player wrestler id. Empty = vacant.
	var reign_days: int      = 0   # days the current champion has held the title

	func to_dict() -> Dictionary:
		return {"id": id, "display_name": display_name, "champion_id": champion_id, "reign_days": reign_days}

	static func from_dict(d: Dictionary) -> ChampionshipRecord:
		var c := ChampionshipRecord.new()
		c.id           = d["id"]
		c.display_name = d["display_name"]
		c.champion_id  = d["champion_id"]
		c.reign_days   = d["reign_days"]
		return c

@export var championships: Array = []  # Array[ChampionshipRecord]


# ---------------------------------------------------------------------------
# Reputation — player's standing with this promotion
# Affects card placement, championship opportunities.
#
# 0–100 scale:
#   0–25:  unknown / unwelcome
#   26–50: on the radar
#   51–75: respected performer
#   76–90: featured act
#   91–100: cornerstone of the promotion
# ---------------------------------------------------------------------------
@export var player_reputation: float = 0.0

# How many shows the player has attended here total.
@export var player_appearances: int = 0


# ---------------------------------------------------------------------------
# Booker relationship quality — separate from general reputation.
# Affects which program beats the booker assigns the player.
# 0–100: 0 = buried, 50 = neutral, 100 = golden boy
# ---------------------------------------------------------------------------
@export var booker_relationship: float = 50.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# Returns true if the given NPC id is on this promotion's roster.
func has_npc(npc_id: String) -> bool:
	return npc_id in roster_ids


# Returns true if the promotion can sign more talent.
func has_roster_space() -> bool:
	return roster_ids.size() < roster_cap


# Adds an NPC to the roster and to home_show's cast. Returns false if at capacity.
func sign_npc(npc_id: String, home_show: ShowResource) -> bool:
	if not has_roster_space():
		return false
	if npc_id in roster_ids:
		return false
	roster_ids.append(npc_id)
	home_show.cast_ids.append(npc_id)
	return true


# Removes an NPC from the roster and its home show (death or release).
func release_npc(npc_id: String) -> void:
	roster_ids.erase(npc_id)
	for show in shows:
		show.cast_ids.erase(npc_id)


# The show whose home cast holds npc_id, or null.
func home_show(npc_id: String) -> ShowResource:
	for show in shows:
		if npc_id in show.cast_ids:
			return show
	return null


func get_show(show_id: String) -> ShowResource:
	for show in shows:
		if show.id == show_id:
			return show
	return null


# Returns the championship record for a given id, or null.
func get_championship(champ_id: String):
	for c in championships:
		if c.id == champ_id:
			return c
	return null


# Updates the champion for a given championship.
# Pass empty string to vacate.
func set_champion(champ_id: String, new_champion_id: String) -> void:
	for c in championships:
		if c.id == champ_id:
			c.champion_id = new_champion_id
			c.reign_days   = 0
			return
	push_warning("PromotionResource.set_champion: championship '%s' not found" % champ_id)


# Ticks reign_days for all championships. Call once per show day.
func tick_championship_reigns() -> void:
	for c in championships:
		if c.champion_id != "":
			c.reign_days += 1

