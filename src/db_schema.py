from enum import StrEnum
from typing import ClassVar


class dbSchema:
	class _table(StrEnum):
		__table__: ClassVar[str]

		@classmethod
		def t(cls) -> str:
			return cls.__table__
		@classmethod
		def q(cls, column: "dbSchema._table") -> str:
			return f"{cls.__table__}.{column.value}"
	class tokens(_table):
		__table__ = "tokens"

		HASH = "hash_token"
		EMAIL = "email"
		JWT = "jwt"
		EXPIRES = "jwt_expires"
		USER_TOKEN = "token"
		UID = "uidHint"
		REQUESTS_CNT = "requests_count"
		LAST_USED = "last_used"
		CREATED = "created_at"
