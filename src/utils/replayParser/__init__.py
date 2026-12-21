from asyncio import sleep
from logging import getLogger

from aiohttp import ClientResponseError
from fastapi import HTTPException, status

import utils.cache as Cache
import utils.connection.network as Network
from utils.replayParser.const import battle_mode_name, difficulty_name, game_type_name
from utils.replayParser.parser import ReplayParser

_logger = getLogger(__name__)

class Replay(dict):
	def __init__(self):
		super().__init__({})
	@classmethod
	async def get(cls, replay_id:int|str):
		self = cls()
		if isinstance(replay_id, str):
			replay_id = int(replay_id, 16) # Forces lowercase hex
		replay_id = f"{replay_id:016x}"

		cache = await self.get_cached(replay_id)
		if cache is not None:
			return cache

		#region wrpl download
		async def get_data():
			async with Network.operation() as session:
				wrpl_num = 0
				wait_time = 1
				overshot = False
				while True:
					url = f"https://wt-replays-cdnnow.cdn.gaijin.net/{replay_id}/{wrpl_num:04d}.wrpl"
					async with Network.head(url, session=session) as r:
						if r.status == 429:
							if wait_time == 60:
								raise HTTPException(429, detail="Replay server rate limit exceeded. Please try again later.")
							await sleep(wait_time)
							wait_time = min(wait_time * 2, 60) # Exponential backoff, max 60 seconds
							continue
						wait_time = 1 # Reset wait time on successful request
						if r.status == 404:
							if wrpl_num == 0:
								raise HTTPException(404, detail="Replay could not be found")
							wrpl_num -= 1
							overshot = True
							continue

						if r.status >= 400:
							raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Replay server gave an error")

						if overshot:
							break
						wrpl_num += 5 # Step by 5 to speed up lookup on larger replays (eg. 3 hour long simulator -> 240 parts)

				try:
					async with Network.get(f"https://wt-replays-cdnnow.cdn.gaijin.net/{replay_id}/{wrpl_num:04d}.wrpl", Network.ReturnType.BIN, session=session) as r:
						return await ReplayParser.from_replay(r)
				except ClientResponseError as e:
					if e.status == 429:
						raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="Replay server rate limit exceeded. Please try again later.") from e
					raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Replay server gave an error") from e

		#endregion
		#region Parse gaijin JSON to proper JSON
		resultsData = await get_data()

		if resultsData is None:
			raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not parse replay")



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
				"mode": battle_mode_name(resultsData.header.chapter_name, resultsData.header.mission_name),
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
	async def get_cached(replay_id: int|str) -> Replay | None:
		if isinstance(replay_id, str):
			replay_id = int(replay_id, 16) # Forces lowercase hex
		replay_id = f"{replay_id:016x}"
		entry = await Cache.CACHES["replay"].get(replay_id)
		return entry.obj if entry is not None else None

	@staticmethod
	def _decode_version(version: int) -> str:
		return ".".join(
			str((version >> shift) & 0xFFFF)
			for shift in (48, 32, 16, 0)
		)
