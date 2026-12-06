from dataclasses import dataclass
from json import JSONDecodeError
from typing import Any

from fastapi import status
from fastapi.exceptions import HTTPException

from utils.connection.blk_utils import Decompress
from utils.replayParser.const import ReplayStructure


@dataclass
class _ReplayHeader:
	#region header fields
	header: int
	header: int
	magic: int
	level_path: str
	mission_file: str
	mission_name: str
	level_path: str
	mission_file: str
	mission_name: str
	environment: str
	weather: str
	footer_blk_offset: int
	difficulty_part_1: int
	difficulty_part_2: int
	session_type: int
	player_count: int
	session_id: int
	replay_part_number: int
	segment_length_sec: int
	skies_initial_random_seed: int
	settings_blk_size: int
	max_respawns: int
	is_world_war: bool
	location_name: str
	start_time: int
	time_limit: int
	score_limit: int
	kill_limit: int
	game_type: int
	restore_type: int
	player_no: int
	num_attempts: int
	max_attempts: int
	is_attempts: bool
	is_limited_ammo: bool
	is_limited_fuel: bool
	is_multiplayer: bool
	game_mode: int
	chapter_name: str
	battle_kill_streak: str
	snapshot_period_sec: int
	game_version: int
	#endregion
	def __init__(self, data: bytes):
		if len(data) < 1234: # ReplayHeader is a fixed 1234 byte struct
			raise HTTPException(status.HTTP_425_TOO_EARLY, "Replay hasn't ended yet, or is not parseable for some reason")
		fields = sorted(ReplayStructure, key = lambda f: f.value[0]) # Sort by index
		offset = 0
		for field in fields:
			field_values = field.value
			if len(field_values) == 2:
				index, field_type = field_values
				size = field_type.value[1]
			elif len(field_values) == 3:
				index, field_type, size = field_values
			else:
				raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Invalid replay header configuration. Please contact an admin about this!")

			ByteSizes = ReplayStructure.ByteSizes
			if field_type is ByteSizes.char:
				value = data[offset:offset+size].split(b"\x00")[0].decode("ascii")
			elif field_type is ByteSizes.boolean:
				value = data[offset] != 0
			elif field_type in [ByteSizes.uint8, ByteSizes.uint16, ByteSizes.uint32, ByteSizes.uint64]:
				value = int.from_bytes(data[offset:offset+size], "little")
			elif field_type is ByteSizes.int32:
				value = int.from_bytes(data[offset:offset+size], "little", signed = True)
			elif field_type is ByteSizes.padding:
				offset += size
				continue

			setattr(self, field.name, value)
			offset += size

	@property
	def difficulty(self) -> int:
		"""Decoded difficulty (0 = arcade, 5 = realistic, 10 = simulator)."""
		return self.difficulty_part_1 & 0x0F

class ReplayParser:
	header: _ReplayHeader
	body: dict[str, Any]
	@classmethod
	async def from_replay(cls, replay:bytes):
		self = cls()

		self.header = _ReplayHeader(replay)
		try:
			self.body = (await Decompress.async_init(replay[self.header.footer_blk_offset:])).as_dict()
			return self
		except RuntimeError:
			return
		except JSONDecodeError as e:
			raise HTTPException(status.HTTP_425_TOO_EARLY, "Replay hasn't ended yet, or is not parseable for some reason") from e
