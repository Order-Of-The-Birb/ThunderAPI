import asyncio
import re
from datetime import UTC, date, datetime, time, timedelta
from math import ceil
from typing import Any

import anyio
from aiohttp import ClientResponseError
from fastapi import HTTPException, status

from config import DISCORD, SQB_SEASON_DATA
from utils.connection import Network

_SEASON_VALID_UNTIL: date = date.fromtimestamp(0)
_SEASON_REFRESH_LOCK: asyncio.Lock = asyncio.Lock()
_LAST_REFRESH: datetime = datetime.fromtimestamp(0, UTC)
_REFRESH_DELAY: timedelta = timedelta(minutes=15)
_LAST_RETRY_AFTER: float = _REFRESH_DELAY.total_seconds()
_LAST_RETURN: tuple[int, str] | None = None
_MAX_PAGES = 10

_SEASON_TITLE_RE = re.compile(r"([0-9]{2}\.[0-9]{2})\s*[-–—]\s*([0-9]{2}\.[0-9]{2})\.([0-9]{4})")
_BRACKET_RE = re.compile(r"max BR (\d+(?:\.\d+)?)\s*\((\d{2}\.\d{2})\D+(\d{2}\.\d{2})\)", re.IGNORECASE)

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

async def get_season() -> tuple[date, date, list[dict[str, datetime|float]]] | None:
	async with await anyio.open_file(SQB_SEASON_DATA, "r") as file:
		lines = await file.readlines()
	try:
		if len(lines) < 2:
			return None
		header = lines[0].split(";")
		start = date.strptime(header[0], "%Y.%m.%d")
		end = date.strptime(header[1], "%Y.%m.%d")
		if start > end:
			return None
		brackets = []
		for line in lines[1:]:
			parts = line.strip().split(";")
			if len(parts) != 3:
				return None
			brackets.append({
				"start":datetime.combine(date.strptime(parts[0], "%Y.%m.%d"), BRACKET_TIMES[0][0], UTC),
				"end":datetime.combine(date.strptime(parts[1], "%Y.%m.%d"), BRACKET_TIMES[1][1], UTC),
				"br":float(parts[2]),
			})
	except (ValueError, IndexError):
		return None
	return start, end, brackets

async def get_brackets() -> list[dict[str, datetime|float]]:
	await refresh_season()

	parsed = await get_season()
	if parsed is None:
		raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Cached season schedule is invalid")
	return parsed[2]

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

def _refresh_check() -> bool:
	now = datetime.now(UTC)

	if _SEASON_VALID_UNTIL >= now.date():
		return False

	if _LAST_RETURN is not None:
		remaining = (_LAST_REFRESH + timedelta(seconds=_LAST_RETRY_AFTER) - now).total_seconds()
		if remaining > 0:
			raise HTTPException(
				*_LAST_RETURN,
				headers={"Retry-After": str(ceil(remaining))}
			)

	return True


def _announcement_content(msg: dict[str, Any]) -> str | None:
	_IS_CROSSPOST = 1 << 1    # 2
	_HAS_SNAPSHOT = 1 << 14   # 16384
	flags = msg.get("flags", 0)
	if flags & _HAS_SNAPSHOT and (snapshots := msg.get("message_snapshots")):
		return snapshots[0]["message"]["content"]
	if flags & _IS_CROSSPOST:
		return msg.get("content") or None
	return None  # not a crosspost/forward -> skip

def _parse_season(content: str) -> tuple[date, list[str]] | None:
	date_match = _SEASON_TITLE_RE.search(content)
	if date_match is None:
		return None
	try:
		year = int(date_match.group(3))
		start_date = date.strptime(f"{date_match.group(1)}.{year}", "%d.%m.%Y")
		end_date = date.strptime(f"{date_match.group(2)}.{year}", "%d.%m.%Y")
	except ValueError:
		return None
	if not (start_date <= datetime.now(UTC).date() <= end_date):
		return None

	lines = [
		f"{start_date.strftime("%Y.%m.%d")};{end_date.strftime("%Y.%m.%d")}\n"
	]
	prev_end: date | None = None
	for week in _BRACKET_RE.finditer(content):
		try:
			bracket_start = date.strptime(f"{week.group(2)}.{year}", "%d.%m.%Y")
			bracket_end = date.strptime(f"{week.group(3)}.{year}", "%d.%m.%Y")
		except ValueError:
			raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Invalid bracket schedule data") from None
		if bracket_start > bracket_end:
			raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Incomplete season schedule")
		expected = start_date if prev_end is None else prev_end + timedelta(days=1)
		if bracket_start != expected:
			raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Incomplete season schedule")
		prev_end = bracket_end
		lines.append(f"{bracket_start.strftime("%Y.%m.%d")};{bracket_end.strftime("%Y.%m.%d")};{float(week.group(1)):.1f}\n")

	if prev_end is None:
		raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Could not parse season brackets")
	if prev_end != end_date:
		raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Incomplete season schedule")
	return end_date, lines

async def refresh_season() -> None:
	global _SEASON_VALID_UNTIL, _LAST_RETURN
	if not _refresh_check():
		return
	if DISCORD.TOKEN is None or DISCORD.CHANNEL_ID is None:
		raise _throw_http(status.HTTP_503_SERVICE_UNAVAILABLE, "This endpoint is currently unavailable")
	async with _SEASON_REFRESH_LOCK:
		if not _refresh_check():
			return
		today = datetime.now(UTC).date()

		if SQB_SEASON_DATA.exists():
			try:
				async with await anyio.open_file(SQB_SEASON_DATA, "r") as file:
					cached = get_season(await file.read())
			except OSError as e:
				raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not read cached schedule") from e
			if cached is not None:
				stored_start, stored_end, _ = cached
				if stored_start <= today <= stored_end:
					_SEASON_VALID_UNTIL = stored_end
					_LAST_RETURN = None
					return # Nothing to update

		params: dict[str, Any] = {"limit": 100}
		for _ in range(_MAX_PAGES):
			try:
				async with Network.get(
					f"https://discord.com/api/v10/channels/{DISCORD.CHANNEL_ID}/messages",
					Network.ReturnType.JSON,
					headers={
						"Authorization": f"Bot {DISCORD.TOKEN}",
						"User-Agent": "DiscordBot (https://github.com/Order-Of-The-Birb/ThunderAPI, 1.0)"
					},
					params=params,
					no_retry=True,
					timeout=30
				) as resp:
					messages: list[dict[str, Any]] = resp
			except ClientResponseError as e:
				if e.status == 429:
					retry_after = float((e.headers or {}).get("Retry-After", 0) or 0)
					raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Discord rate limit exceeded", retry_after) from e
				raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Could not retrieve schedule data") from e
			except Exception as e:
				raise _throw_http(status.HTTP_502_BAD_GATEWAY, "Could not retrieve schedule data") from e

			if not messages:
				break

			for msg in messages:
				if msg.get("type") != 0:
					continue
				content = _announcement_content(msg)
				if content is None or "season schedule for squadron battles" not in content.lower():
					continue
				parsed = _parse_season(content)
				if parsed is None:
					continue
				end_date, lines = parsed

				tmp = SQB_SEASON_DATA.with_suffix(".tmp")
				async with await anyio.open_file(tmp, "w") as file:
					await file.writelines(lines)
				tmp.replace(SQB_SEASON_DATA)
				_SEASON_VALID_UNTIL = end_date
				_LAST_RETURN = None
				return

			params["before"] = messages[-1]["id"]

		raise _throw_http(status.HTTP_503_SERVICE_UNAVAILABLE, "No season schedule found")

def _throw_http(code:int, message:str, retry_after: float = 0) -> HTTPException:
	global _LAST_RETURN, _LAST_REFRESH, _LAST_RETRY_AFTER

	_LAST_REFRESH = datetime.now(UTC)
	_LAST_RETURN = (code, message)
	_LAST_RETRY_AFTER = max(_REFRESH_DELAY.total_seconds(), retry_after)
	return HTTPException(code, message, {"Retry-After": str(ceil(_LAST_RETRY_AFTER))})
