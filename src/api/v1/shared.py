from datetime import UTC, datetime

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import Field, StringConstraints
from typing_extensions import Annotated

import utils
from utils import users_auth
from utils.auth import LoginEntry

security = HTTPBearer(description = "Get the token from `POST /v1/login`")
optional_security = HTTPBearer(auto_error = False)

class Authentication:
	@staticmethod
	async def _track_usage(user: LoginEntry):
		# move the existing flush/counter block here
		flush = False
		async with users_auth._auth_used_lock:
			cache = users_auth._auth_used_cache.setdefault(user.entry.hashed, {"cnt": 0})
			cache["cnt"] += 1
			cache["used"] = datetime.now(UTC)
			if cache["cnt"] >= 10:
				user.entry.requests_count += cache["cnt"]
				user.entry.last_used = cache["used"]
				cache["cnt"] = 0
				flush = True
		if flush:
			await user.entry._write_values()

	@staticmethod
	async def get_auth(credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)]):
		user = await users_auth.get(credentials.credentials)
		if not user:
			raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
		user = user.getEntry()
		await Authentication._track_usage(user)
		return user

	@staticmethod
	async def get_server_auth(
		credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(optional_security)] = None
	) -> LoginEntry:
		if utils.server_auth is None:
			if credentials is None:
				raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Server account unavailable, you must log in with an account")
			return await Authentication.get_auth(credentials)

		entry = utils.server_auth.getLogin()
		if entry is None:
			if credentials is None:
				raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Server account unavailable, you must log in with an account")
			return await Authentication.get_auth(credentials)
		return entry

	@staticmethod
	async def get_optional_auth(
		credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(optional_security)]
	) -> LoginEntry:
		if credentials is not None:
			user = await users_auth.get(credentials.credentials)
			if user is not None:
				user = user.getEntry()
				await Authentication._track_usage(user)
				return user
			raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
		return await Authentication.get_server_auth(credentials)


TokenBearer =  Annotated[LoginEntry, Depends(Authentication.get_auth)			]
ServerBearer = Annotated[LoginEntry, Depends(Authentication.get_server_auth)	]
OptionalAuth = Annotated[LoginEntry, Depends(Authentication.get_optional_auth)	]

IntString = Annotated[
	str,
	StringConstraints(pattern = r"^\d+$"),
	Field(
		description = "Integer value represented as a string to avoid precision loss when JSON clients (JavaScript/IEEE-754) parse large 64-bit integers above 2^53 − 1.",
		coerce_numbers_to_str = True,
		examples = ["10016", "652677", "62762477"]
	),
]
FloatString = Annotated[
	str,
	StringConstraints(pattern = r"^\d+(?:\.\d+)?$"),
	Field(
		description = "Floating point value represented as a string to avoid precision loss when JSON clients (JavaScript/IEEE-754) parse decimal values as binary floating point (IEEE-754 doubles).",
		coerce_numbers_to_str = True,
		examples = ["0.005", "1.0", "4.3"]
	),
]
IpString = Annotated[
	str,
	StringConstraints(pattern = r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$"),
	Field(description = "IP address represented as a string", examples = ["0.0.0.0", "192.168.0.1", "127.0.0.1"])
]
