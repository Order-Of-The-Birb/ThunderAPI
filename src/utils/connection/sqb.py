import asyncio
import re
from datetime import UTC, date, datetime, time, timedelta
from math import ceil
from typing import Any

import anyio
from fastapi import HTTPException, status

from config import DISCORD, SQB_SEASON_DATA
from utils.connection import Network

_SEASON_VALID_UNTIL: date = date.fromtimestamp(0)
_SEASON_REFRESH_LOCK: asyncio.Lock = asyncio.Lock()
_LAST_REFRESH: datetime = datetime.fromtimestamp(0, UTC)
_REFRESH_DELAY: timedelta = timedelta(minutes=15)
_LAST_RETURN: tuple[int, str] | None = None

BRACKET_TIMES = (
	(
		time(hour=1, minute=0, tzinfo=UTC),
		time(hour=7, minute=0, tzinfo=UTC)
	),
	(
		time(hour=14, minute=0, tzinfo=UTC),
		time(hour=22, minute=0, tzinfo=UTC)
	)
)

async def get_brackets() -> list[dict[str, datetime|float]]:
	await refresh_season()

	async with await anyio.open_file(SQB_SEASON_DATA, "r") as file:
		content = await file.readlines()
	brackets = []
	for bracket in content[1:]:
		parts = bracket.strip().split(";")
		if len(parts) != 3:
			raise ValueError("Invalid season csv format")
		brackets.append({
			"start":datetime.combine(date.strptime(parts[0], "%Y.%m.%d"), BRACKET_TIMES[0][0], UTC),
			"end":datetime.combine(date.strptime(parts[1], "%Y.%m.%d"), BRACKET_TIMES[1][1], UTC),
			"br":float(parts[2]),
		})
	return brackets

async def get_current_bracket() -> dict[str, datetime|float]:
	brackets = await get_brackets()
	rn = datetime.now(UTC)
	for week in brackets:
		if week["start"] <= rn <= week["end"]:
			return week
	for week in brackets:
		if week["start"] > rn:
			return week
	raise HTTPException(status.HTTP_404_NOT_FOUND, "Could not find current bracket data")
async def get_next_bracket() -> dict[str, datetime|float]:
	brackets = await get_brackets()
	rn = datetime.now(UTC)
	for week in brackets:
		if week["start"] > rn:
			return week
	raise HTTPException(status.HTTP_404_NOT_FOUND, "Could not find next bracket data")

def _refresh_check() -> bool:
	now = datetime.now(UTC)

	if _SEASON_VALID_UNTIL >= now.date():
		return False

	remaining = (_LAST_REFRESH + _REFRESH_DELAY - now).total_seconds()

	if remaining > 0:
		if _LAST_RETURN is not None:
			raise HTTPException(
				*_LAST_RETURN,
				headers={"Retry-After": str(ceil(remaining))}
			)
		return False

	return True


async def refresh_season() -> None:
	global _SEASON_VALID_UNTIL, _LAST_REFRESH, _LAST_RETURN
	if not _refresh_check():
		return
	if DISCORD.TOKEN is None or DISCORD.CHANNEL_ID is None:
		raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "This endpoint is currently unavailable")
	async with _SEASON_REFRESH_LOCK:
		if not _refresh_check():
			return
		if not SQB_SEASON_DATA.exists():
			SQB_SEASON_DATA.write_text("1970.01.01;1970.01.01")
		async with await anyio.open_file(SQB_SEASON_DATA, "r") as file:
			header = (await file.readline()).strip().split(";")
			stored_start = date.strptime(header[0], "%Y.%m.%d")
			stored_end = date.strptime(header[1], "%Y.%m.%d")
			if stored_start <= datetime.now(UTC).date() <= stored_end:
				_SEASON_VALID_UNTIL = stored_end
				_LAST_RETURN = None
				return # Nothing to update

		try:
			async with Network.get(
				f"https://discord.com/api/v10/channels/{DISCORD.CHANNEL_ID}/messages",
				Network.ReturnType.JSON,
				headers={"Authorization": f"Bot {DISCORD.TOKEN}"},
				params={"limit": 100}
			) as resp:
				messages: list[dict[str, Any]] = resp
		except Exception as e:
			raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Could not retrieve schedule data") from e
		for msg in messages:
			if msg["type"] != 0:
				continue
			if snapshots := msg.get("message_snapshots"):
				content:str = snapshots[0]["message"]["content"]
			else:
				content:str = msg["content"]
			if "season schedule for squadron battles" not in content.lower():
				continue
			try:
				date_match = re.search(r"([0-9]{2}\.[0-9]{2}) - ([0-9]{2}\.[0-9]{2})\.([0-9]{4})", content)
				if date_match is None:
					raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Could not parse season dates")
				year = int(date_match.group(3))
				start_date = date.strptime(f"{date_match.group(1)}.{year}", "%d.%m.%Y")
				end_date = date.strptime(f"{date_match.group(2)}.{year}", "%d.%m.%Y")
			except ValueError as e:
				raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Invalid season schedule data") from e
			if not (start_date <= datetime.now(UTC).date() <= end_date):
				continue

			lines = [
				f"{start_date.strftime("%Y.%m.%d")};{end_date.strftime("%Y.%m.%d")}\n"
			]
			try:
				for week in re.finditer(r"max BR (\d+(?:\.\d+)?) \((\d{2}\.\d{2})\D+(\d{2}\.\d{2})\)", content, re.IGNORECASE):
					bracket_start = date.strptime(f"{week.group(2)}.{year}", "%d.%m.%Y")
					bracket_end = date.strptime(f"{week.group(3)}.{year}", "%d.%m.%Y")
					lines.append(f"{bracket_start.strftime("%Y.%m.%d")};{bracket_end.strftime("%Y.%m.%d")};{float(week.group(1)):.1f}\n")
			except ValueError as e:
				raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Invalid bracket schedule data") from e

			if len(lines) == 1:
				raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Could not parse season brackets")

			tmp = SQB_SEASON_DATA.with_suffix(".tmp")
			async with await anyio.open_file(tmp, "w") as file:
				await file.writelines(lines)
			tmp.replace(SQB_SEASON_DATA)
			_SEASON_VALID_UNTIL = end_date
			_LAST_REFRESH = datetime.now(UTC)
			_LAST_RETURN = None
			return
		raise _throw_http(status.HTTP_503_SERVICE_UNAVAILABLE, "No season schedule found")

def _throw_http(code:int, message:str) -> HTTPException:
	global _LAST_RETURN, _LAST_REFRESH

	_LAST_REFRESH = datetime.now(UTC)
	_LAST_RETURN = (code, message)
	return HTTPException(code, message, {"Retry-After": str(ceil(_REFRESH_DELAY.total_seconds()))})
