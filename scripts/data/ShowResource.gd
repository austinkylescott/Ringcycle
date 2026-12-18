extends Resource
class_name ShowResource

# ---------------------------------------------------------------------------
# ShowResource — one weekly show of the promotion. It airs one episode a week
# on its weekday. Its home cast is the NPCs dealt to it, and it has its own
# midcard and world titles. The player has no home show and works any
# episode.
# ---------------------------------------------------------------------------

@export var id: String = ""              # e.g. "clash"; episode entries carry it
@export var display_name: String = ""    # e.g. "Tuesday Clash"
@export var weekday: int = 1             # 1=Mon … 7=Sun
@export var cast_ids: Array[String] = [] # NPC ids whose home show this is
@export var titles: Array[TitleResource] = []  # in Titles.KINDS order
