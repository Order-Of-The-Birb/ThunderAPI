from json import loads as stdlib_loads
from typing import Any

from orjson import JSONDecodeError, loads

_DIGITS = bytes.maketrans(b"0123456789", b"0" * 10)


def decode_json(data: bytes) -> Any:
	# orjson can silently round integers outside its 64-bit range. A run of
	# 19 digits can overflow a signed integer, so use Python's exact parser.
	if b"0" * 19 in data.translate(_DIGITS):
		return stdlib_loads(data)
	try:
		return loads(data)
	except JSONDecodeError:
		# Keep the previous handling of BOMs, non-finite numbers and binary BLK.
		return stdlib_loads(data)
