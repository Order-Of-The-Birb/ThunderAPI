from datetime import UTC, datetime

from utils.auth import LoginEntry
from utils.connection import Request
from utils.helper import dictUtil

from .models import GamemodesEnum, PlayerRank, TerseReturnModel


async def get_terse(user:LoginEntry, *userIds:int|str) -> dict[str, TerseReturnModel]:
	if (len(userIds) == 0):
		return {}
	data = await Request.send_template(
		user,
		"get_users_terse_info",
		usersList=";".join(str(i) for i in userIds)
	)
	SANITIZE = (
		dictUtil.KeyRem(
			"background",
			"showcase",
			"title",
			"shcType",
			"pilotId",
			"pilotIcon",
			"frame"
		),
		dictUtil.KeyMod("nick", new_name="username")
	)
	for k in dict(data):
		data[k] = await dictUtil.run_all(data.pop(k), SANITIZE)

	return data


async def _get_public_userstat(user: LoginEntry, userid: int) -> dict:
	return await Request.send_template(user, "get_public_userstat", userId=userid)


async def get_user_meta(user: LoginEntry, userid: int) -> dict:
	data = await _get_public_userstat(user, userid)
	level = PlayerRank.get_level(data["exp"])
	meta = {
		"id": int(data["userid"]),
		"nick": data["nick"],
		"last_login": datetime.fromtimestamp(data["lastDay"], UTC).date(),
		"registered_at": datetime.fromtimestamp(data["registerDay"], UTC),
		"rank": {"title": PlayerRank.from_level(level).name, "level": level},
		"numEliteUnits": data["numEliteUnits"],
		"penaltyStatus": data["penaltyStatus"]
	}
	if "clanTag" in data:
		meta["clan"] = {
			"tag": data["clanTag"],
			"name": data["clanName"],
			"type": data["clanType"],
			"role": data["clanMemberRole"],
			"id": int(data["clanId"])
		}
	return meta


async def get_user_stats(user: LoginEntry, userid: int, mode: GamemodesEnum) -> dict:
	stats = (await _get_public_userstat(user, userid))["userstat"]
	key = "simulation" if mode == GamemodesEnum.simulator and "simulation" in stats else mode.value
	return stats[key]["total"] if key in stats else {}


async def get_user_countries(user: LoginEntry, userid: int) -> dict:
	data = await _get_public_userstat(user, userid)
	countries = {}
	for country, ranks in data["era"].items():
		counts = data["unitsPerCountry"].get(country, {})
		countries[country.removeprefix("country_")] = {
			"max_ranks": ranks,
			"numUnits": counts.get("numUnits", 0),
			"numEliteUnits": counts.get("numEliteUnits", 0),
			"current_lineup": tuple(data["slots"].get(country, {})),
			"units": tuple(data["aircrafts"].get(country, {}))
		}
	return countries


async def get_user_summary(user: LoginEntry, userid: int) -> dict:
	summary = (await _get_public_userstat(user, userid))["summary"]
	for modes in summary.values():
		if "hardcore" in modes:
			modes["simulator"] = modes.pop("hardcore")
	return summary

