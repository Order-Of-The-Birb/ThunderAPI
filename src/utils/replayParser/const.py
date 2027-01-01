from enum import Enum, auto
from logging import getLogger as _getLogger

_logger = _getLogger(__name__)

class ReplayStructure(Enum):
	# https://github.com/FURRO404/WT_KNOWLEDGE_DOCS/blob/master/docs/03-replays.md#12-the-fixed-header-1234-bytes
	class ByteSizes(Enum):
		uint8 = (auto(), 1)
		uint16 = (auto(), 2)
		uint32 = (auto(), 4)
		uint64 = (auto(), 8)
		int32 = (auto(), 4)
		char = (auto(), 1)
		padding = (auto(), 1)
		boolean = (auto(), 1)
	# (index, type, size (optional))
	header = (auto(), ByteSizes.uint32)
	magic = (auto(), ByteSizes.uint32)
	level_path = (auto(), ByteSizes.char, 128)
	mission_file = (auto(), ByteSizes.char, 260)
	mission_name = (auto(), ByteSizes.char, 128)
	environment = (auto(), ByteSizes.char, 128)
	weather = (auto(), ByteSizes.char, 32)
	footer_blk_offset = (auto(), ByteSizes.uint32)
	difficulty_part_1 = (auto(), ByteSizes.uint64)
	difficulty_part_2 = (auto(), ByteSizes.uint64)
	_pad1 = (auto(), ByteSizes.padding, 20) # Unknown
	session_type = (auto(), ByteSizes.uint32)
	player_count = (auto(), ByteSizes.uint32)
	session_id = (auto(), ByteSizes.uint64)
	replay_part_number = (auto(), ByteSizes.uint16)
	segment_length_sec = (auto(), ByteSizes.uint16)
	skies_initial_random_seed = (auto(), ByteSizes.uint32)
	settings_blk_size = (auto(), ByteSizes.uint32)
	_pad3 = (auto(), ByteSizes.padding, 23)
	max_respawns = (auto(), ByteSizes.int32)
	is_world_war = (auto(), ByteSizes.boolean)
	location_name = (auto(), ByteSizes.char, 128)
	start_time = (auto(), ByteSizes.uint32)
	time_limit = (auto(), ByteSizes.uint32)
	score_limit = (auto(), ByteSizes.uint32)
	kill_limit = (auto(), ByteSizes.uint32)
	game_type = (auto(), ByteSizes.uint32)
	restore_type = (auto(), ByteSizes.uint32)
	player_no = (auto(), ByteSizes.int32) # Always 0x80000000 for server replays
	_pad4 = (auto(), ByteSizes.padding, 4) # Unknown
	num_attempts = (auto(), ByteSizes.uint32)
	max_attempts = (auto(), ByteSizes.uint32)
	is_attempts = (auto(), ByteSizes.boolean)
	is_limited_ammo = (auto(), ByteSizes.boolean)
	is_limited_fuel = (auto(), ByteSizes.boolean)
	is_multiplayer = (auto(), ByteSizes.boolean)
	_pad5 = (auto(), ByteSizes.padding, 12) # Unused
	game_mode = (auto(), ByteSizes.uint32)
	chapter_name = (auto(), ByteSizes.char, 128)
	battle_kill_streak = (auto(), ByteSizes.char, 128)
	snapshot_period_sec = (auto(), ByteSizes.uint16)
	game_version = (auto(), ByteSizes.uint64)

DIFFICULTY_NAMES = {
	0: "arcade",
	5: "realistic",
	10: "simulator",
}

# Mission file directory segments (lowercased) -> conventional mode. Checked before CHAPTER_MODES.
MISSION_PATH_MODES = {
	"enduring_confrontation": "enduring_confrontation",
}

# Exact chapter_name (lowercased) -> conventional mode. Checked before MISSION_MODES.
CHAPTER_MODES = {
	"air_ground_dom": "domination",
	"air_ground_conq": "conquest",
	"base_dom": "operation",
	"alt_dom": "alternate_history",
	"air_dom": "domination",
	"air_naval_dom": "domination",
	"air_naval_conq": "conquest",
	"air_naval_bttl": "battle",
}

# Fallback: mission-name token -> conventional mode.
MISSION_MODES = {
	"dom":       "domination",
	"bttl":      "battle",
	"conq":      "conquest",
	"conq2":     "conquest_2",
	"conq3":     "conquest_3",
	"assault":   "assault",
	"frontline": "frontline",
	"ec":        "enduring_confrontation",
	"air_dom":   "domination",
	"ndom":		 "domination",
	"nconq": 	 "conquest",
	"nbttl":	 "battle",
	"ad":		 "domination",
	"adn":		 "domination",
	"adto":		 "domination",
}


def difficulty_name(value: int) -> str:
	return DIFFICULTY_NAMES.get(value, "Unknown")

def battle_mode_name(chapter_name: str, mission_name: str, mission_file: str = "") -> str:
	for segment in mission_file.replace("\\", "/").lower().split("/")[:-1]:
		mode = MISSION_PATH_MODES.get(segment)
		if mode is not None:
			return mode
	mode = CHAPTER_MODES.get(chapter_name.lower())
	if mode is not None:
		return mode
	mission = mission_name.lower()
	for token in sorted(MISSION_MODES, key=len, reverse=True):
		if mission.endswith(f"_{token}") or f"_{token}_" in mission:
			return MISSION_MODES[token]
	_logger.warning(f"Unknown battle mode values given: \n\t{chapter_name =}\n\t{mission_name =}\n\t{mission_file =}")
	return "unknown"

def game_type_name(value: int) -> str:
	# The header's game_type is a mission-settings bitmask, not a
	# matchmaking-queue indicator: 0x400000 is gt_use_orders and
	# 0x800000 is gt_auto_spawn. It can't distinguish the queue, so
	# return unknown until a verified matchmaking field is available.
	return "unknown"
