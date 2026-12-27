from datetime import datetime
from enum import Enum, IntEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from api.v1.shared import IntString

PLATFORM_NAMES = Literal["PC", "PSN_TRANSFER_PC", "PSN", "XBOX_TRANSFER_PC", "XBOX"]
class Actions(Enum):
	rem = (0, "Kick user/Leave")
	add = (1, "Accept membership request")
	role = (2, "Role change")
	reject_candidate = (3, "Rejected membership request")
	info = (4, "Squadron info changed")
	create = (5, "Squadron created")
class Roles(IntEnum):
	COMMANDER = 1
	OFFICER = 2
	PRIVATE = 3
	NONE = 4
	DEPUTY = 5
	SERGEANT = 6
class RolesDisplay(Enum):
	COMMANDER = "Commander"
	OFFICER = "Officer"
	PRIVATE = "Private"
	NONE = "Unknown"
	DEPUTY = "Deputy"
	SERGEANT = "Sergeant"
class Platforms(Enum):
	MAC = 1
	WINDOWS = 2
	MAC_M_SERIES = 5
	PS4 = 7
	LINUX = 9
	XBOX_ONE = 11
	XBOX_SERIES_XS = 12
	PS5 = 15

class ApplicantModel(BaseModel):
	uid: IntString
	nickname: str
	timestamp: int
	comment: str
	offset: int | None = Field(
		default=None,
		description="Estimated UTC offset in hours, rounded down to the nearest whole hour. A VPN can affect the estimate."
	)

class MemberModel(BaseModel):
	class enumModel(BaseModel):
		name: str
		value: int
	uid: IntString
	nickname: str
	rank: int = Field(description="Squadron role. 1 = Commander, 2 = Deputy, 3 = Officer, 4 = Sergeant, 5 = Private, 6 = None/null (only used in certain cases)")
	platform: int | None = Field(description="Last reported game client platform of the member. 1 = Windows, 2 = MacOS (x86_64), 3 = PS4, 4 = Linux, 5 = Xbox One, 6 = Xbox Series X/S, 7 = PS5, 8 = MacOS (Apple silicon). Returns null on unrecognized value, if this happens, please open an issue with the warning log line attached, if there isn't one yet for the value", default=None)
	max_unit_rank: int | None = None
	accepted_by: IntString | None = None
	accepted_by_nick: str | None = None
	joined_at: int

class LogsModel(BaseModel):
	last_log: str = Field(alias="lastLog", serialization_alias="last_log")
	logs: list[ClanLogs]
	class ClanLogs(BaseModel):
		class _userEntry(BaseModel):
			id: IntString
			nickname: str
		class _action(BaseModel):
			value: int
			detail: str

		class _roleChange(BaseModel):
			old: str | None = Field(default=None, description="Previous role. Only present for role-change log entries.")
			new: str | None = Field(default=None, description="New role. Only present for role-change log entries.")


		timestamp: int
		affected: _userEntry | None = Field(default=None, exclude_if=lambda x: x is None)
		action: _action
		admin: _userEntry | None = Field(default=None, exclude_if=lambda x: x is None)
		role_change: _roleChange | None = Field(default=None, exclude_if=lambda x: x is None, alias="roleChange", serialization_alias="role_change")

class ClanLeaderboardModel(BaseModel):
	class ClanStatsModel(BaseModel):
		rating: int
		flight_time: float
		air_kills: int
		ground_kills: int
		battles: int
		wins: int
		deaths: int
		activity: int
	id: IntString
	pos: int
	stats: ClanStatsModel
	name: str
	tag: str

class ClanModel(BaseModel):
	class ClanSeasonRatingRewardsModel(BaseModel):
		timestamp: int | None = Field(default=None, alias="t", serialization_alias="timestamp")
		season_id: int | None = Field(default=None, alias="seasonId", serialization_alias="season_id")
		season_start_timestamp: int | None = Field(default=None, alias="seasonStartTimestamp", serialization_alias="season_start_timestamp")
		season_end_timestamp: int | None = Field(default=None, alias="seasonEndTimestamp", serialization_alias="season_end_timestamp")
		num_in_year: int | None = Field(default=None, alias="numInYear", serialization_alias="num_in_year")
		regalia_tags: str | None = Field(default=None, alias="regaliaTags", serialization_alias="regalia_tags")

	class astatModel(BaseModel):
		deaths_hist: int | None = None
		ftime_hist: int | None = None
		akills_hist: int | None = None
		dr_era5_hist: int | None = None
		gkills_hist: int | None = None
		battles_hist: int | None = None
		wins_hist: int | None = None
		dr_era0_arc: int | None = None
		dr_era0_hist: int | None = None
		dr_era0_sim: int | None = None
		dr_era1_arc: int | None = None
		dr_era1_hist: int | None = None
		dr_era1_sim: int | None = None
		dr_era2_arc: int | None = None
		dr_era2_hist: int | None = None
		dr_era2_sim: int | None = None
		dr_era3_arc: int | None = None
		dr_era3_hist: int | None = None
		dr_era3_sim: int | None = None
		dr_era4_arc: int | None = None
		dr_era4_hist: int | None = None
		dr_era4_sim: int | None = None
		dr_era5_arc: int | None = None
		dr_era5_sim: int | None = None
		dr_era6_arc: int | None = None
		dr_era6_hist: int | None = None
		dr_era6_sim: int | None = None
		dr_era7_arc: int | None = None
		dr_era7_hist: int | None = None
		dr_era7_sim: int | None = None
		dr_era8_arc: int | None = None
		dr_era8_hist: int | None = None
		dr_era8_sim: int | None = None
		dr_era9_arc: int | None = None
		dr_era9_hist: int | None = None
		dr_era9_sim: int | None = None
		activity: int
		clan_activity_by_periods: int
	pos: int | None = None
	id: IntString | None = None
	autoaccept: bool | None = None
	created_at: int | None = Field(default=None, alias="cdate", serialization_alias="created_at")
	changed_by_uid: IntString | None = None
	changed_time: int | None = None
	creator_uid: IntString | None = None
	description: str | None = Field(default=None, alias="desc", serialization_alias="description")
	members_count: int | None = Field(default=None, alias="members_cnt", serialization_alias="members_count")
	name: str | None = None
	region: str | None = None
	slogan: str | None = None
	status: str | None = None
	tag: str | None = None
	clan_season_rating_rewards: ClanSeasonRatingRewardsModel | dict | None = Field(default=None, alias="clanSeasonRatingRewards", serialization_alias="clan_season_rating_rewards")
	members: list[MemberModel] | None = None
	membership_req: dict | None = None
	astat: astatModel | None = None
	clan_reward_rating_per_user: dict | None = Field(default=None, alias="clanRewardRatingPerUser_60", serialization_alias="clan_reward_rating_per_user")
	applicants: list[ApplicantModel] | None = Field(default=None, exclude_if=lambda x: x is None)

	model_config = ConfigDict(extra="allow")

class ClanSearchResultModel(BaseModel):
	id: IntString
	name: str
	tag: str
	members: list[MemberModel]
	desc: str
	slogan: str | None
	region: str | None

class SQBTimeBracket(BaseModel):
	start: datetime
	end: datetime
	br: float

class CurrentSQBBracket(BaseModel):
	bracket: SQBTimeBracket
	start: datetime | None = None
	end: datetime | None = None
