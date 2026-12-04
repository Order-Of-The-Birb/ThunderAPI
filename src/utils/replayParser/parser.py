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
	magic: int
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
	game_mode: int
	chapter_name: str
	battle_kill_streak: str
	snapshot_period_sec: int
	game_version: int
	#endregion
	def __init__(self, data: bytes):
		fields = sorted(ReplayStructure, key = lambda f: f.value[0]) # Sort by index
		offset = 0
		for field in fields:
			index, size, field_type = field.value

			if field_type == "_i32":
				value = int.from_bytes(data[offset:offset+size.value], "little", signed = True)
			elif field_type is str:
				value = data[offset:offset+size].split(b"\x00")[0].decode("ascii")
			elif field_type is bool:
				value = data[offset] != 0
			elif field_type is int:
				value = int.from_bytes(data[offset:offset+size.value], "little")
			elif field_type is None: # Padding
				offset += size
				continue

			setattr(self, field.name, value)
			offset += size

	@property
	def difficulty(self) -> int:
		"""Decoded difficulty (0 = Arcade, 5 = Realistic, 10 = Simulator)."""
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
