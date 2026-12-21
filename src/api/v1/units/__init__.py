import asyncio
from collections.abc import Mapping
from enum import StrEnum
from logging import getLogger
from os import getenv
from typing import Any

from fastapi import APIRouter, HTTPException, Path, Query, status
from fastapi import Request as faRequest
from pydantic import JsonValue
from typing_extensions import Annotated

from api.shared import limiter
from utils.vehicleParser import Vehicle, shared
from utils.vehicleParser.localization import Languages

from .models import LocalizationModel, UnitEconomyModel

_logger = getLogger(__name__)
_gamefiles_update_task: asyncio.Task[None] | None = None

router = APIRouter(
	tags = ["units"],
	responses = {status.HTTP_404_NOT_FOUND: {"description": "Not found"}},
	prefix = "/units"
)

async def _update_gamefiles():
	try:
		await shared.update_gamefiles()
	except Exception:
		_logger.exception("Could not update vehicle game data")


def _request_gamefiles_update():
	global _gamefiles_update_task
	if _gamefiles_update_task is None or _gamefiles_update_task.done():
		_gamefiles_update_task = asyncio.create_task(_update_gamefiles())


def _unit_entry(unit: str, catalog: Mapping[str, object]) -> dict[str, Any]:
	if not catalog:
		_request_gamefiles_update()
		raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Vehicle data not loaded. Please try again later")
	entry = catalog.get(unit)
	if not isinstance(entry, dict):
		raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")
	return entry


class LanguagesCompat(StrEnum):
	en = "en"
	fr = "fr"
	it = "it"
	de = "de"
	es = "es"
	ru = "ru"
	pl = "pl"
	cs = "cs"
	tr = "tr"
	zh = "zh"
	ja = "ja"
	pt = "pt"
	uk = "uk"
	sr = "sr"
	hu = "hu"
	kr = "kr"
	be = "be"
	ro = "ro"
	zh_tw = "zh_tw"
	zh_cn = "zh_cn"
	vi = "vi"

@router.get(
	"/{unit}/localization",
	response_model = LocalizationModel
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "units")
async def localize_unit(
	request: faRequest,
	unit: Annotated[str, Path(description = "The internal hash of the vehicle")],
	language: Annotated[LanguagesCompat, Query(description = "The language to get the localization for (e.g. en, de, fr)")] = LanguagesCompat.en
):
	if not shared.UNIT_LOC:
		_request_gamefiles_update()
		raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Vehicle localizations not loaded. Please try again later")
	if unit not in shared.UNIT_LOC:
		raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")
	lang = Languages[language.value]
	unit_loc = shared.UNIT_LOC[unit]

	short = unit_loc.get("short", {})
	shop = unit_loc.get("shop", {})
	if (lang.value not in short or lang.value not in shop) or (short[lang.value] is None or shop[lang.value] is None):
		raise HTTPException(status.HTTP_404_NOT_FOUND, "Localization not found for vehicle")
	return_dict = {
		"short": unit_loc["short"][lang.value],
		"long": unit_loc["shop"][lang.value]
	}
	if return_dict["short"] is None or return_dict["long"] is None:
		raise HTTPException(status.HTTP_404_NOT_FOUND, "Localization not found for vehicle")
	return return_dict


@router.get(
	"/{unit}/stats",
	response_model = dict[str, JsonValue],
	summary = "Get vehicle stat card data",
	description = "Available fields vary by vehicle. An empty object means the vehicle has no stat card data.",
	responses = {status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "Vehicle data is still loading"}}
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "units")
async def unit_stats(
	request: faRequest,
	unit: Annotated[str, Path(description = "The internal ID of the vehicle")],
):
	return _unit_entry(unit, shared.VEHICLE_DATA).get("Shop") or {}


@router.get(
	"/{unit}/economy",
	response_model = UnitEconomyModel,
	summary = "Get vehicle economy data and battle ratings",
	responses = {status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "Vehicle data is still loading"}}
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "units")
async def unit_economy(
	request: faRequest,
	unit: Annotated[str, Path(description = "The internal ID of the vehicle")],
):
	return Vehicle._wpcost.from_json(_unit_entry(unit, shared.WPCOST)).to_json()
