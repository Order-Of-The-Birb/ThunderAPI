from datetime import UTC, datetime, timedelta
from os import getenv

from fastapi import APIRouter, Form, HTTPException, Path, Query, status
from fastapi import Request as faRequest
from typing_extensions import Annotated

from api.shared import limiter
from api.v1.clans.backend import (
	getClan,
	getLeaderboard,
	getLogs,
	searchClan,
)
from api.v1.models import GenericEmptyResponse
from api.v1.shared import OptionalAuth, ServerBearer, TokenBearer
from utils.connection import Request, sqb

from .models import (
	ApplicantModel,
	ClanLeaderboardModel,
	ClanModel,
	ClanSearchResultModel,
	CurrentSQBBracket,
	LogsModel,
	Roles,
	RolesDisplay,
	SQBTimeBracket,
)

squadronId = Annotated[int, Path(title="The squadron's ID", gt=0)]
gaijinUserId = Annotated[int, Path(title="The user's ID", gt=0)]

router = APIRouter(
	prefix="/clans",
	tags=["clans"],
	responses={status.HTTP_404_NOT_FOUND: {"description": "Not found"}}
)

@router.post(
	"/apply/{clanId}",
	summary="Sends an application to the squadron, if allowed",
	responses={
		status.HTTP_409_CONFLICT: {"description": "User is already in a squadron"}
	},
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def send_application(
	request: faRequest,
	user: TokenBearer,
	clanId: squadronId,
	comment: Annotated[str, Query(description="The message sent with the application. Doesn't appear ingame, only through this API, so if the squadron isn't using an API, they won't see it")] = ""
):
	response = await Request.send_template(
		user,
		"clan_membership_request",
		remove_keys=set(["cancelRequest"]),
		_id=clanId,
		comments=comment
	)
	return {"success": response.get("clanTag") is not None}

@router.post(
	"/cancelApply",
	summary="Cancels the current squadron application",
	responses={
		status.HTTP_409_CONFLICT: {"description": "User is already accepted into the squadron. Use the `leave` endpoint instead"}
	},
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def unsend_application(
	request: faRequest,
	user: TokenBearer,
	comment: str = ""
):
	response = await Request.send_template(
		user,
		"clan_membership_request",
		remove_keys=set(["_id"]),
		comments=comment,
		cancelRequest=True
	)
	return {"success": response.get("clanTag") is None}

@router.post(
	"/leave",
	summary="Leaves the current squadron",
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def leave_squadron(
	request: faRequest,
	user: TokenBearer
):
	response = await Request.send_template(
		user,
		"clan_leave"
	)
	return {"success": response.get("clanTag") is None}

@router.get(
	"/applicants/{clanId}",
	summary="Gets the currently applying members",
	response_model=list[ApplicantModel]
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_applicants(
	request: faRequest,
	user: ServerBearer,
	clanId: squadronId
):
	clanData = await getClan(user, clanId)
	applicants = clanData.get("applicants")
	if applicants is None:
		return []
	return applicants
@router.post(
	"/accept/{userId}",
	responses={
		status.HTTP_200_OK: {
			"model": GenericEmptyResponse,
			"description": "Successfully accepted the applicant",
		},
		status.HTTP_403_FORBIDDEN: {
			"description": "You do not have permission to accept applicants"
		},
		status.HTTP_404_NOT_FOUND: {
			"description": "The given user is not an applicant"
		}
	},
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def accept_applicant(
	request: faRequest,
	user: TokenBearer,
	userId: gaijinUserId,
	role:RolesDisplay = RolesDisplay.PRIVATE
):
	squadronId = await user.entry.getSquadronId()
	if squadronId is None:
		raise HTTPException(403, "User is not part of a squadron")
	data = await Request.send_template(
		user,
		"clan_accept_membership_request",
		userId=userId,
		_id=squadronId,
		role=Roles[role.name.upper()].value
	)
	return data

@router.post(
	"/reject/{userId}",
	responses={
		status.HTTP_200_OK: {"model": GenericEmptyResponse, "description":"Successfully rejected user"},
		status.HTTP_404_NOT_FOUND: {"description":"Applicant could not be found"},
		status.HTTP_403_FORBIDDEN: {"description":"You do not have permission to reject applicants"}
	},
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def reject_applicant(
	request: faRequest,
	user: TokenBearer,
	userId: gaijinUserId,
	message: Annotated[str, Query(title="Message to include alongside rejection")] = "",
):
	squadronId = await user.entry.getSquadronId()
	if squadronId is None:
		raise HTTPException(403, "User is not part of a squadron")
	data = await Request.send_template(
		user,
		"clan_reject_membership_request",
		userId=userId,
		_id=squadronId,
		comments=message
	)
	return data

@router.post(
	"/role/{userId}",
	summary="Set a member's role",
	description="Requires `Deputy` or `Commander` level in squadron",
	responses={
		status.HTTP_200_OK: {"model": GenericEmptyResponse},
		status.HTTP_403_FORBIDDEN: {"description": "You do not have the required permissions"}
	},
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def change_role(
	request: faRequest,
	user: TokenBearer,
	userId: gaijinUserId,
	role: Annotated[RolesDisplay, Query(title="The role to assign")],
):
	role = Roles[role.name]
	data = await Request.send_template(
		user,
		"clan_change_member_role",
		userid=userId,
		role=role.value
	)
	return data

@router.post(
	"/kick/{userId}",
	summary="Kicks the given user",
	description="Requires either `Officer`, `Deputy` or `Commander` rank to remove someone else",
	response_model=GenericEmptyResponse
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def kick_member(
	request: faRequest,
	user: TokenBearer,
	userId: gaijinUserId,
	reason: Annotated[str, Form(title="The reason for kicking")] = "",
):
	data = await Request.send_template(
		user,
		"clan_dismiss_member",
		userid=userId,
		comments=reason
	)
	return data

@router.get(
	"/logs/{clanId}",
	summary="Gets the squadron logs",
	response_model=LogsModel
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_clan_logs(
	request: faRequest,
	user: OptionalAuth,
	clanId: squadronId,
	limit: Annotated[int, Query(title="The max amount to get at once", gt=0, le=50)] = 10,
	fromEntry: Annotated[str, Query(title="The last call's 'last_log' value to begin searching from")] = None,
):
	return await getLogs(user, clanId, limit, fromEntry)

@router.get(
	"/search",
	summary="Search for squadron",
	response_model=list[ClanSearchResultModel]
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_clan_search(
	request: faRequest,
	user: ServerBearer,
	clanName: Annotated[str, Query(title="Squadron name to look up")] = None,
	clanTag: Annotated[str, Query(title="Squadron tag to look up")] = None,
	limit: Annotated[int, Query(title="Amount of squadrons to return", gt=0, lt=50)] = 10,
	page: Annotated[int, Query(title="The page to display. Count starts from 0", ge=0)] = 0,
):
	return await searchClan(user, clanName=clanName, clanTag=clanTag, limit=limit, page=page)

@router.get(
	"/leaderboard",
	summary="Gets the leaderboard of squadrons.",
	response_model=list[ClanLeaderboardModel]
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_clan_leaderboard(
	request: faRequest,
	user: ServerBearer,
	limit: Annotated[int, Query(title="The max amount to get at once", gt=0, le=50)] = 20,
	page: Annotated[int, Query(title="The page to look up. Starts from 0.", ge=0)] = 0,
):
	return await getLeaderboard(user, limit, page)

@router.get(
	"/leaderboard/{clanId}",
	summary="Gets the leaderboard position of a given squadron.",
	responses={
		404: {"description": "Clan not found"}
	},
	response_model=ClanLeaderboardModel
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_clan_leaderboard_position(
	request: faRequest,
	user: ServerBearer,
	clanId: Annotated[int, Path(title="The squadron's ID")],
):
	r = await getLeaderboard(user, clanId=clanId)

	if r is None or len(r) < 1:
		raise HTTPException(404, "Clan not found")

	return r[0]

@router.get(
	"/sqb",
	summary="Returns the current season's SQB/SRB battle rating brackets",
	description="Data is obtained from <a href = \"https://forum.warthunder.com/t/season-schedule-for-squadron-battles-01-09-31-10-2026/4446\">the forum post</a>, so after 2026 this endpoint will throw `HTTP 503` errors until a new solution is found",
	response_model=tuple[SQBTimeBracket, ...],
	responses={
		status.HTTP_502_BAD_GATEWAY: {
			"description": "Could not retrieve or parse season schedule data from Discord",
			"headers": {
				"Retry-After": {
					"description": "Seconds until the next refresh attempt",
					"schema": {"type": "integer"}
				}
			}
		},
		status.HTTP_503_SERVICE_UNAVAILABLE: {
			"description": "Discord integration is not configured or no current season schedule is available",
			"headers": {
				"Retry-After": {
					"description": "Seconds until the next refresh attempt",
					"schema": {"type": "integer"}
				}
			}
		},
	}
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_brackets(
	request: faRequest
):
	return await sqb.get_brackets()

@router.get(
	"/sqb/current",
	summary="Returns the current SQB/SRB bracket, and if one is open, also returns it's start and end time. If currently there is no open timebracket, it returns the next bracket's start and end",
	description="Data is obtained from <a href = \"https://forum.warthunder.com/t/season-schedule-for-squadron-battles-01-09-31-10-2026/4446\">the forum post</a>, so after 2026 this endpoint will throw `HTTP 503` errors until a new solution is found",
	response_model=CurrentSQBBracket,
	responses={
			status.HTTP_502_BAD_GATEWAY: {
				"description": "Could not retrieve or parse season schedule data from Discord",
				"headers": {
					"Retry-After": {
						"description": "Seconds until the next refresh attempt",
						"schema": {"type": "integer"}
					}
				}
			},
			status.HTTP_503_SERVICE_UNAVAILABLE: {
				"description": "Discord integration is not configured or no current season schedule is available",
				"headers": {
					"Retry-After": {
						"description": "Seconds until the next refresh attempt",
						"schema": {"type": "integer"}
					}
				}
			},
		}
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_current_bracket(
	request: faRequest
):
	bracket = await sqb.get_current_bracket()

	rn = datetime.now(UTC)
	date = max(rn.date(), bracket["start"].date())
	last_date = bracket["end"].date()

	while date <= last_date:
		for start, end in sqb.BRACKET_TIMES:
			start_dt = datetime.combine(date, start, UTC)
			end_dt = datetime.combine(date, end, UTC)
			if start_dt <= rn <= end_dt:
				return {
					"bracket": bracket,
					"start": start_dt,
					"end": end_dt
				}
			if start_dt > rn:
				return {
					"bracket": bracket,
					"start": start_dt,
					"end": end_dt
				}
		date += timedelta(days=1)

	return {
		"bracket": bracket
	}

@router.get(
	"/{clanId}",
	summary="Gets data about the given squadron",
	response_model=ClanModel
)
@limiter.shared_limit(getenv("REGULAR_RATE_LIMIT", "30/minute"), "clans")
async def get_clan(
	request: faRequest,
	user: ServerBearer,
	clanId: Annotated[int, Path(title="The squadron's ID")],
):
	return await getClan(user, clanId)
