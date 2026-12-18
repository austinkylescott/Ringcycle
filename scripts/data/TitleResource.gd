extends Resource
class_name TitleResource

# ---------------------------------------------------------------------------
# TitleResource — one title of one show: its midcard title or its world
# title. Titles.KINDS says which card positions are eligible for each kind.
# ---------------------------------------------------------------------------

@export var id: String = ""            # e.g. "clash_world"
@export var display_name: String = ""  # e.g. "Clash World Title"
@export var kind: String = ""          # a Titles.KINDS key: "midcard" or "world"
@export var champion_id: String = ""   # an NPC id, "player", or "" when vacant
@export var reign_days: int = 0
# The winner of this cycle's No. 1 Contender's match, until the PLE books
# their title shot.
@export var contender_id: String = ""
# A match for this title that waits for the player to work tonight's show:
# {"kind": "contender" or "title", "day": absolute_day, "ids": entrant ids}.
@export var booked: Dictionary = {}
