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


# Every show's titles, show by show.
func titles() -> Array[TitleResource]:
	var out: Array[TitleResource] = []
	for show in shows:
		out.append_array(show.titles)
	return out


# True when wrestler_id holds a title of kind on any show, or of any kind
# when kind is "".
func holds(wrestler_id: String, kind: String = "") -> bool:
	return titles().any(func(t: TitleResource): return t.champion_id == wrestler_id and kind in ["", t.kind])


# A wrestler who dies or retires leaves every title they hold vacant, and
# drops out of every title picture. A booked No. 1 Contender's match left
# with one entrant makes them the No. 1 Contender.
func vacate(wrestler_id: String) -> void:
	for t in titles():
		if t.champion_id == wrestler_id:
			t.champion_id = ""
			t.reign_days = 0
		if t.contender_id == wrestler_id:
			t.contender_id = ""
		var ids: Array = t.booked.get("ids", [])
		if wrestler_id in ids:
			ids.erase(wrestler_id)
			if ids.size() < 2:
				if t.booked["kind"] == "contender":
					t.contender_id = ids[0]
				t.booked = {}


# Call once per day.
func tick_title_reigns() -> void:
	for t in titles():
		if t.champion_id != "":
			t.reign_days += 1
