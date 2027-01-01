from asyncio import sleep
from logging import getLogger

from aiohttp import ClientResponseError, ClientSession
from fastapi import HTTPException, status

import utils.cache as Cache
import utils.connection.network as Network
from utils.replayParser.const import battle_mode_name, difficulty_name, game_type_name
from utils.replayParser.parser import ReplayParser

_logger = getLogger(__name__)


async def _part_exists(session: ClientSession, base_url: str, part: int) -> bool:
	wait_time = 1
	while True:
		async with Network.head(f"{base_url}/{part:04d}.wrpl", session=session) as response:
			code = response.status
		if code == 404:
			return False
		if code == 429:
			if wait_time == 60:
				raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="Replay server rate limit exceeded. Please try again later.")
			await sleep(wait_time)
			wait_time = min(wait_time * 2, 60)
			continue
		if code >= 400:
			raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Replay server gave an error")
		return True


async def _last_part(session: ClientSession, base_url: str) -> int:
	if not await _part_exists(session, base_url, 0):
		raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Replay could not be found")

	# Parts are consecutive. Double the probe index until we find a missing part.
	block_size = 5
	present, upper = 0, block_size
	while await _part_exists(session, base_url, upper):
		present, upper = upper, upper * 2

	while upper - present > block_size:
		middle = (present + upper) // 2
		if await _part_exists(session, base_url, middle):
			present = middle
		else:
			upper = middle

	# Keep the short backwards scan within the final block. Both endpoints are known.
	for part in range(upper - 1, present, -1):
		if await _part_exists(session, base_url, part):
			return part
	return present


async def _download_replay(replay_id: str) -> ReplayParser | None:
	base_url = f"https://wt-replays-cdnnow.cdn.gaijin.net/{replay_id}"
	async with Network.operation() as session:
		part = await _last_part(session, base_url)
		try:
			async with Network.get(f"{base_url}/{part:04d}.wrpl", Network.ReturnType.BIN, session=session) as data:
				return await ReplayParser.from_replay(data)
		except ClientResponseError as e:
			if e.status == 429:
				raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="Replay server rate limit exceeded. Please try again later.") from e
			raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Replay server gave an error") from e


class Replay(dict):
	@classmethod
	async def get(cls, replay_id: int | str):
		replay_id = cls._normalize_id(replay_id)
		entry = await Cache.CACHES["replay"].get(replay_id)
		if entry is not None:
			return entry.obj

		resultsData = await _download_replay(replay_id)
		if resultsData is None:
			raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not parse replay")

		#region Parse gaijin JSON to proper JSON
		self = cls()
		self.update({
			"status": "OK",
			"matchId": resultsData.header.session_id,
			"match": {
				"version": resultsData.header.magic,
				"map": resultsData.header.level_path,
				"mapSettings": resultsData.header.mission_file,
				"mapType": resultsData.header.mission_name,
				"difficulty": difficulty_name(resultsData.header.difficulty),
				"battleType": resultsData.header.chapter_name,
				"mode": battle_mode_name(
					resultsData.header.chapter_name,
					resultsData.header.mission_name,
					resultsData.header.mission_file,
				),
				"gameVersion": self._decode_version(resultsData.header.game_version),
				"weather": resultsData.header.weather,
				"gameTypeName": game_type_name(resultsData.header.game_type),
				"killLimit": resultsData.header.kill_limit,
				"scoreLimit": resultsData.header.score_limit,
				"timeLimit": resultsData.header.time_limit,
				"startTime": resultsData.header.start_time,
				"playerCount": resultsData.header.player_count,
				"isLimitedAmmo": resultsData.header.is_limited_ammo,
				"isLimitedFuel": resultsData.header.is_limited_fuel
			},
			"results": {
				"spectators": {},
				"team1": {},
				"team2": {}
			}
		})
		if self["match"]["difficulty"] == "Unknown":
			_logger.warning(f"Unhandled difficulty type found in replay {replay_id}: {resultsData.header.difficulty}")
		_ = resultsData.body
		for user in _["player"]:

			if user["userId"] == "-1":
				continue

			user:dict[str, str|int|bool]
			add_obj = {
				"clanTag": user.get("clanTag", None),
				"nickname": user["name"],
				"autosquad": user.get("autosquad", False),
				"squadId": user.get("squadId", None),
				"stats": {
					"kills": user.get("kills", 0),
					"groundKills": user.get("groundKills", 0),
					"humanKills": user.get("humanKills", 0),
					"navalKills": user.get("navalKills", 0),
					"teamKills": user.get("teamKills", 0),
					"aiKills": user.get("aiKills", 0),
					"aiGroundKills": user.get("aiGroundKills", 0),
					"aiNavalKills": user.get("aiNavalKills", 0),
					"assists": user.get("assists", 0),
					"deaths": user.get("deaths", 0),
					"captureZone": user.get("captureZone", 0),
					"damageZone": user.get("damageZone", 0),
					"score": user.get("score", 0),
					"awardDamage": user.get("awardDamage", 0),
					"missileEvades": user.get("missileEvades", 0),
					"ammoInterceptions": user.get("shellIntgerceptions", 0) # Intentionally set to "shellIntgerceptions"
				},
				"lineup" : {}
			}
			lineupData = _["matchingInfo"].get(str(user["userId"]))
			add_obj["lineup"]["vehicles"] = {}
			if lineupData is not None:
				for key, value in lineupData["crafts_info"].items():
					if key == "__array":
						continue
					add_obj["lineup"]["vehicles"][value["name"]] = {
						"rank": value["rank"],
						"battlerating": round(value["mrank"] / 3 + 1, 1)
					}
				try:
					add_obj["lineup"]["maxBr"] = round(lineupData["mrank"] / 3 + 1, 1)
				except KeyError:
					add_obj["lineup"]["maxBr"] = max(i["battlerating"] for i in add_obj["lineup"]["vehicles"].values())
			else:
				add_obj["lineup"]["maxBr"] = None

			if add_obj["squadId"] == int(user["userId"]):
				add_obj.pop("squadId", None)
			if add_obj["clanTag"] == "":
				add_obj.pop("clanTag", None)

			match user["team"]:
				case 0:
					team = "spectators"
				case 1:
					team = "team1"
				case 2:
					team = "team2"
				case _:
					raise RuntimeError(f"Invalid team value {user["team"]} found")
			self["results"][team][user["userId"]] = add_obj
		# endregion
		await Cache.CACHES["replay"].add(replay_id, self)
		return self

	@staticmethod
	def _normalize_id(replay_id: int | str) -> str:
		if isinstance(replay_id, str):
			replay_id = int(replay_id, 16)
		return f"{replay_id:016x}"

	@classmethod
	async def get_cached(cls, replay_id: int | str) -> Replay | None:
		entry = await Cache.CACHES["replay"].get(cls._normalize_id(replay_id))
		return entry.obj if entry is not None else None

	@staticmethod
	def _decode_version(version: int) -> str:
		return ".".join(
			str((version >> shift) & 0xFFFF)
			for shift in (48, 32, 16, 0)
		)
