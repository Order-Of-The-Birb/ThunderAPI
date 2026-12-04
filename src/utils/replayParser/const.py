from enum import Enum, IntEnum, auto
from logging import getLogger as _getLogger

_logger = _getLogger(__name__)

class ReplayStructure(Enum):
	# Mirrors ReplayHeader from DagorEngine (see WrplReplayParser: replay/include/Replay/ReplayStructs.h)
	class ByteSizes(IntEnum):
		u8 = 1
		u16 = 2
		u32 = 4
		u64 = 8
		char = 1
		padding = 1
	header = (auto(), ByteSizes.u32, int) # (index, size, type)
	magic = (auto(), ByteSizes.u32, int)
	level_path = (auto(), ByteSizes.char * 128, str)
	mission_file = (auto(), ByteSizes.char * 260, str)
	mission_name = (auto(), ByteSizes.char * 128, str)
	environment = (auto(), ByteSizes.char * 128, str)
	weather = (auto(), ByteSizes.char * 32, str)
	footer_blk_offset = (auto(), ByteSizes.u32, int)
	difficulty_part_1 = (auto(), ByteSizes.u64, int)
	difficulty_part_2 = (auto(), ByteSizes.u64, int)
	_pad1 = (auto(), ByteSizes.padding * 20, None)
	session_type = (auto(), ByteSizes.u32, int)
	player_count = (auto(), ByteSizes.u32, int)
	session_id = (auto(), ByteSizes.u64, int)
	replay_part_number = (auto(), ByteSizes.u8, int)
	_pad2 = (auto(), ByteSizes.padding * 1, None)
	segment_length_sec = (auto(), ByteSizes.u16, int)
	skies_initial_random_seed = (auto(), ByteSizes.u32, int)
	settings_blk_size = (auto(), ByteSizes.u16, int)
	_pad3 = (auto(), ByteSizes.padding * 29, None)
	is_world_war = (auto(), ByteSizes.u8, bool)
	location_name = (auto(), ByteSizes.char * 128, str)
	start_time = (auto(), ByteSizes.u32, int)
	time_limit = (auto(), ByteSizes.u32, int)
	score_limit = (auto(), ByteSizes.u32, int)
	kill_limit = (auto(), ByteSizes.u32, int)
	game_type = (auto(), ByteSizes.u32, int)
	restore_type = (auto(), ByteSizes.u32, int)
	player_no = (auto(), ByteSizes.u32, "_i32")
	_pad4 = (auto(), ByteSizes.padding * 4, None)
	num_attempts = (auto(), ByteSizes.u32, int)
	max_attempts = (auto(), ByteSizes.u32, int)
	is_attempts = (auto(), ByteSizes.u8, bool)
	is_limited_ammo = (auto(), ByteSizes.u8, bool)
	is_limited_fuel = (auto(), ByteSizes.u8, bool)
	_pad5 = (auto(), ByteSizes.padding * 13, None)
	game_mode = (auto(), ByteSizes.u32, int)
	chapter_name = (auto(), ByteSizes.char * 128, str)
	battle_kill_streak = (auto(), ByteSizes.char * 128, str)
	snapshot_period_sec = (auto(), ByteSizes.u16, int)
	game_version = (auto(), ByteSizes.u64, int)

DIFFICULTY_NAMES = {
	0: "arcade",
	5: "realistic",
	10: "simulator",
}

# Exact chapter_name (lowercased) -> conventional mode. Checked before MISSION_MODES.
CHAPTER_MODES = {
	"air_ground_dom": "domination",
	"air_ground_conq": "conquest",
	"base_dom": "operation",
	"alt_dom": "alternate_history",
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
	"air_dom":   "air_domination",
}


def difficulty_name(value: int) -> str:
	return DIFFICULTY_NAMES.get(value, "Unknown")

def battle_mode_name(chapter_name: str, mission_name: str) -> str:
	mode = CHAPTER_MODES.get(chapter_name.lower())
	if mode is not None:
		return mode
	mission = mission_name.lower()
	for token in sorted(MISSION_MODES, key = len, reverse = True):
		if token in mission:
			return MISSION_MODES[token]
	_logger.warning(f"Unknown battle mode values given: \n\t{chapter_name =}\n\t{mission_name =}")
	return "unknown"

def game_type_name(value: int) -> str:
	# game_type is a bitmask. Observed so far:
	#   bit 22 (0x400000) set                  => random battles
	#   bit 22 clear, bit 23 (0x800000) set    => squadron battles
	if value & 0x400000:
		return "random_battles"
	if value & 0x800000:
		return "squadron_battles"
	_logger.warning(f"Unknown game type value given: {value:X}")
	return "unknown"
