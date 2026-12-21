from typing import Literal

from pydantic import BaseModel, Field

from api.v1.shared import IntString, IpString


class SearchModel(BaseModel):
	class ReplayEntry(BaseModel):
		class PlayerEntry(BaseModel):
			user_id: IntString = Field(alias = "userId")
			name: str
			fake_name: str = Field(alias = "fakeName")
		session_id: str = Field(alias = "sessionId")
		session_id_hex: str = Field(alias = "sessionIdHex")
		policy: int
		title: str
		mission_name: str = Field(alias = "missionName")
		mission_description: str = Field(alias = "missionDescription")
		tournament_name: str = Field(alias = "tournamentName")
		start_time: int = Field(alias = "startTime")
		end_time: int = Field(alias = "endTime")
		total_views: int = Field(alias = "totalViews")
		statistic_group: str = Field(alias = "statisticGroup")
		url: str
		version: int
		team_names: None = Field(alias = "teamNames")
		game_version: IpString = Field(alias = "gameVersion")
		clan_battle: bool = Field(alias = "clanBattle")
		is_completed: bool = Field(alias = "isCompleted")
		is_newbies: bool = Field(alias = "isNewbies")
		game_type: str = Field(alias = "gameType")
		game_mode: str = Field(alias = "gameMode")
		players: dict[Literal["team_1", "team_2"], list[PlayerEntry]]

	class PaginationModel(BaseModel):
		next_num: int = Field(alias = "nextNum")
		first_page: int
		items: list[int]
		sum_pages: int = Field(alias = "sumPages")
	offset: int
	limit: int
	items: list[ReplayEntry]
	count: int
	total_count: int
	pagination: PaginationModel
	parts_count: int = Field(alias = "partsCount")
	visible: int
	id: str

class ResultsModel(BaseModel):
	class UserModel(BaseModel):
		class StatsModel(BaseModel):
			kills: int
			ground_kills: int = Field(alias = "groundKills")
			human_kills: int = Field(alias = "humanKills")
			naval_kills: int = Field(alias = "navalKills")
			team_kills: int = Field(alias = "teamKills")
			ai_kills: int = Field(alias = "aiKills")
			ai_ground_kills: int = Field(alias = "aiGroundKills")
			ai_naval_kills: int = Field(alias = "aiNavalKills")
			assists: int
			deaths: int
			capture_zone: int = Field(alias = "captureZone")
			damage_zone: int = Field(alias = "damageZone")
			score: int
			award_damage: int = Field(alias = "awardDamage")
			missile_evades: int = Field(alias = "missileEvades")
			ammo_interceptions: int = Field(alias = "ammoInterceptions")
		class LineupModel(BaseModel):
			class VehicleModel(BaseModel):
				rank: int
				battlerating: float
			vehicles: dict[str, VehicleModel] = Field(
				description = "Vehicles in the lineup of the player. Key is the internal name of the vehicle, such as `germ_leopard_2pl`",
				examples = [
				{
					"ef_2000_block_10": {
						"rank": 9,
						"battlerating": 13.3
					},
				}, {
					"germ_leopard_2pl": {
						"rank": 8,
						"battlerating": 11.3
					},
				}, {
					"tiger_had_spain": {
						"rank": 7,
						"battlerating": 9.7
					}
				}]
			)
			max_br: float | None = Field(
				default = None,
				exclude_if = lambda x: x is None,
				description = "Maximum battle rating of the user's lineup",
				examples = [6.7, 8.0, 9.7],
				alias = "maxBr"
			)
		clan_tag: str | None = Field(
			default = None,
			exclude_if = lambda x: x is None,
			description = "Clan tag of the user, if applicable. Includes border",
			examples = ["┾PECK┿"],
			alias = "clanTag"
		)
		nickname: str
		autosquad: bool = Field(description = "Whether the user was assigned into a squad automatically")
		squad_id: int | None = Field(
			default = None,
			exclude_if = lambda x: x is None,
			description = "Squad ID of the user. Number is still generated if not in a squad. Looks like 4000+ are players playing alone",
			examples = [1001, 1002, 1000, 4096, 4097, 4098],
			alias = "squadId"
		)
		stats: StatsModel
		lineup: LineupModel

	spectators: dict[IntString, UserModel]
	team1: dict[IntString, UserModel]
	team2: dict[IntString, UserModel]
class MatchModel(BaseModel):
	version: int = Field(
		description = "Replay format version (magic), changes with each major game version",
		examples = [101374]
	)
	map: str = Field(
		description = "Map of the match. Uses internal name",
		examples = ["levels/avg_abandoned_factory.bin", "levels/avg_tunisia_desert.bin"]
	)
	map_settings: str = Field(
		description = "Map settings of the match.",
		examples = ["gamedata/missions/cta/tanks/abandoned_factory/abandoned_factory_dom.blk", "gamedata/missions/cta/tanks/tunisia/tunisia_02_bttl.blk"],
		alias = "mapSettings"
	)
	map_type: str = Field(
		description = "Gamemode of the match, seems to be derived from `mapSettings`",
		examples = ["tunisia_02_Bttl", "abandoned_factory_dom"],
		alias = "mapType"
	)
	difficulty: str = Field(
		description = "Gamemode of the match",
		examples = ["arcade", "realistic", "simulator"]
	)
	battle_type: str = Field(
		alias = "battleType"
	)
	mode: str = Field(
		description = "Conventional game mode derived from the battle type, such as `domination` or `conquest`",
		examples = ["domination", "conquest", "battle"]
	)
	game_version: int = Field(
		description = "Client game version as a 64-bit integer",
		alias = "gameVersion"
	)
	weather: str = Field(
		description = "Weather condition string of the match"
	)
	game_type_name: str = Field(
		description = "Matchmaking queue of the battle; currently `unknown` because the header bitmask describes mission settings, not the queue",
		alias = "gameTypeName"
	)
	kill_limit: int = Field(
		description = "Kill limit of the match",
		alias = "killLimit"
	)
	score_limit: int = Field(
		description = "Score limit of the match",
		alias = "scoreLimit"
	)
	time_limit: int = Field(
		description = "Time limit of the match in seconds",
		alias = "timeLimit"
	)
	start_time: int = Field(
		description = "Match start time (unix timestamp)",
		alias = "startTime"
	)
	player_count: int = Field(
		description = "Number of players in the match",
		alias = "playerCount"
	)
	is_limited_ammo: bool = Field(
		description = "Whether the match had limited ammo",
		alias = "isLimitedAmmo"
	)
	is_limited_fuel: bool = Field(
		description = "Whether the match had limited fuel",
		alias = "isLimitedFuel"
	)
class DataModel(BaseModel):
	status: Literal["OK"] = "OK"

	match_id: IntString = Field(alias = "matchId")
	match: MatchModel = Field(exclude_if = lambda x: x is None)
	results: ResultsModel = Field(exclude_if = lambda x: x is None)
class ReplayNotFoundModel(BaseModel):
	detail: str = "Replay could not be found"
	status: Literal["NOT_FOUND"] = "NOT_FOUND"
