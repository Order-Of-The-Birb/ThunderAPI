from typing import Literal

from pydantic import BaseModel, Field

from api.v1.shared import IntString, VersionString


class SearchModel(BaseModel):
	class ReplayEntry(BaseModel):
		class PlayerEntry(BaseModel):
			user_id: IntString = Field(alias="userId", serialization_alias="user_id")
			name: str
			fake_name: str = Field(alias="fakeName", serialization_alias="fake_name")
		session_id: str = Field(alias="sessionId", serialization_alias="session_id")
		session_id_hex: str = Field(alias="sessionIdHex", serialization_alias="session_id_hex")
		policy: int
		title: str
		mission_name: str = Field(alias="missionName", serialization_alias="mission_name")
		mission_description: str = Field(alias="missionDescription", serialization_alias="mission_description")
		tournament_name: str = Field(alias="tournamentName", serialization_alias="tournament_name")
		start_time: int = Field(alias="startTime", serialization_alias="start_time")
		end_time: int = Field(alias="endTime", serialization_alias="end_time")
		total_views: int = Field(alias="totalViews", serialization_alias="total_views")
		statistic_group: str = Field(alias="statisticGroup", serialization_alias="statistic_group")
		url: str
		version: int
		team_names: None = Field(alias="teamNames", serialization_alias="team_names")
		game_version: VersionString = Field(alias="gameVersion", serialization_alias="game_version")
		clan_battle: bool = Field(alias="clanBattle", serialization_alias="clan_battle")
		is_completed: bool = Field(alias="isCompleted", serialization_alias="is_completed")
		is_newbies: bool = Field(alias="isNewbies", serialization_alias="is_newbies")
		game_type: str = Field(alias="gameType", serialization_alias="game_type")
		game_mode: str = Field(alias="gameMode", serialization_alias="game_mode")
		players: dict[Literal["team_1", "team_2"], list[PlayerEntry]]

	class PaginationModel(BaseModel):
		next_num: int = Field(alias="nextNum", serialization_alias="next_num")
		first_page: int
		items: list[int]
		sum_pages: int = Field(alias="sumPages", serialization_alias="sum_pages")
	offset: int
	limit: int
	items: list[ReplayEntry]
	count: int
	total_count: int
	pagination: PaginationModel
	parts_count: int = Field(alias="partsCount", serialization_alias="parts_count")
	visible: int
	id: str

class ResultsModel(BaseModel):
	class UserModel(BaseModel):
		class StatsModel(BaseModel):
			kills: int
			ground_kills: int = Field(alias="groundKills", serialization_alias="ground_kills")
			human_kills: int = Field(alias="humanKills", serialization_alias="human_kills")
			naval_kills: int = Field(alias="navalKills", serialization_alias="naval_kills")
			team_kills: int = Field(alias="teamKills", serialization_alias="team_kills")
			ai_kills: int = Field(alias="aiKills", serialization_alias="ai_kills")
			ai_ground_kills: int = Field(alias="aiGroundKills", serialization_alias="ai_ground_kills")
			ai_naval_kills: int = Field(alias="aiNavalKills", serialization_alias="ai_naval_kills")
			assists: int
			deaths: int
			capture_zone: int = Field(alias="captureZone", serialization_alias="capture_zone")
			damage_zone: int = Field(alias="damageZone", serialization_alias="damage_zone")
			score: int
			award_damage: int = Field(alias="awardDamage", serialization_alias="award_damage")
			missile_evades: int = Field(alias="missileEvades", serialization_alias="missile_evades")
			ammo_interceptions: int = Field(alias="ammoInterceptions", serialization_alias="ammo_interceptions")
		class LineupModel(BaseModel):
			class VehicleModel(BaseModel):
				rank: int
				battlerating: float
			vehicles: dict[str, VehicleModel] = Field(
				description="Vehicles in the lineup of the player. Key is the internal name of the vehicle, such as `germ_leopard_2pl`",
				examples=[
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
				default=None,
				exclude_if=lambda x: x is None,
				description="Maximum battle rating of the user's lineup",
				examples=[6.7, 8.0, 9.7],
				alias="maxBr", serialization_alias="max_br"
			)
		clan_tag: str | None = Field(
			default=None,
			exclude_if=lambda x: x is None,
			description="Clan tag of the user, if applicable. Includes border",
			examples=["┾PECK┿"],
			alias="clanTag", serialization_alias="clan_tag"
		)
		nickname: str
		autosquad: bool = Field(description="Whether the user was assigned into a squad automatically")
		squad_id: int | None = Field(
			default=None,
			exclude_if=lambda x: x is None,
			description="Squad ID of the user. Number is still generated if not in a squad. Looks like 4000+ are players playing alone",
			examples=[1001, 1002, 1000, 4096, 4097, 4098],
			alias="squadId", serialization_alias="squad_id"
		)
		stats: StatsModel
		lineup: LineupModel

	spectators: dict[IntString, UserModel]
	team1: dict[IntString, UserModel]
	team2: dict[IntString, UserModel]
class MatchModel(BaseModel):
	version: int = Field(
		description="Replay format version (magic), changes with each major game version",
		examples=[101374]
	)
	map: str = Field(
		description="Map of the match. Uses internal name",
		examples=["levels/avg_abandoned_factory.bin", "levels/avg_tunisia_desert.bin"]
	)
	map_settings: str = Field(
		description="Map settings of the match.",
		examples=["gamedata/missions/cta/tanks/abandoned_factory/abandoned_factory_dom.blk", "gamedata/missions/cta/tanks/tunisia/tunisia_02_bttl.blk"],
		alias="mapSettings", serialization_alias="map_settings"
	)
	map_type: str = Field(
		description="Gamemode of the match, seems to be derived from `mapSettings`",
		examples=["tunisia_02_Bttl", "abandoned_factory_dom"],
		alias="mapType", serialization_alias="map_type"
	)
	difficulty: str = Field(
		description="Gamemode of the match",
		examples=["arcade", "realistic", "simulator"]
	)
	battle_type: str = Field(
		alias="battleType", serialization_alias="battle_type"
	)
	mode: str = Field(
		description="Conventional game mode derived from the battle type, such as `domination` or `conquest`",
		examples=["domination", "conquest", "battle"]
	)
	game_version: VersionString = Field(
		description="Client game version string, such as `2.63.0.26`",
		alias="gameVersion", serialization_alias="game_version"
	)
	weather: str = Field(
		description="Weather condition string of the match"
	)
	game_type_name: str = Field(
		description="Matchmaking queue of the battle; currently `unknown` because the header bitmask describes mission settings, not the queue",
		alias="gameTypeName", serialization_alias="game_type_name"
	)
	kill_limit: int = Field(
		description="Kill limit of the match",
		alias="killLimit", serialization_alias="kill_limit"
	)
	score_limit: int = Field(
		description="Score limit of the match",
		alias="scoreLimit", serialization_alias="score_limit"
	)
	time_limit: int = Field(
		description="Time limit of the match in seconds",
		alias="timeLimit", serialization_alias="time_limit"
	)
	start_time: int = Field(
		description="Match start time (unix timestamp)",
		alias="startTime", serialization_alias="start_time"
	)
	player_count: int = Field(
		description="Number of players in the match",
		alias="playerCount", serialization_alias="player_count"
	)
	is_limited_ammo: bool = Field(
		description="Whether the match had limited ammo",
		alias="isLimitedAmmo", serialization_alias="is_limited_ammo"
	)
	is_limited_fuel: bool = Field(
		description="Whether the match had limited fuel",
		alias="isLimitedFuel", serialization_alias="is_limited_fuel"
	)
class DataModel(BaseModel):
	status: Literal["OK"] = "OK"

	match_id: IntString = Field(alias="matchId", serialization_alias="match_id")
	match: MatchModel = Field(exclude_if=lambda x: x is None)
	results: ResultsModel = Field(exclude_if=lambda x: x is None)
class ReplayNotFoundModel(BaseModel):
	detail: str = "Replay could not be found"
	status: Literal["NOT_FOUND"] = "NOT_FOUND"
