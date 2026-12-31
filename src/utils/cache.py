import asyncio
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from logging import getLogger
from typing import Any, Awaitable, Callable, Coroutine

_logger = getLogger(__name__)

@dataclass(slots=True)
class Cache[T]:

	@dataclass(slots=True)
	class Entry[T]:
		key: str
		obj: T
		created: datetime = field(default_factory=lambda: datetime.now(UTC))

	ON_EMPTY: Callable[[], Any] = lambda: ...
	index: OrderedDict[str, Entry] = field(default_factory=OrderedDict)
	CLEANUP_AFTER: timedelta = field(default_factory=lambda: timedelta(minutes=15))
	LOCK: asyncio.Lock = field(default_factory=lambda: asyncio.Lock())

	def _expire_locked(self) -> None:
		if not self.index:
			return
		now = datetime.now(UTC)
		while self.index:
			if now - next(iter(self.index.values())).created <= self.CLEANUP_AFTER:
				return
			self.index.popitem(last=False)
		self.ON_EMPTY()

	async def cleanup(self) -> None:
		async with self.LOCK:
			self._expire_locked()

	async def add(self, key: str, obj: T) -> None:
		async with self.LOCK:
			self.index[key] = self.Entry(key, obj)
			# Replacing a key renews its lifetime, so it must expire last.
			self.index.move_to_end(key)

	async def clear(self) -> None:
		async with self.LOCK:
			self.index.clear()

	async def get(self, key: str) -> Entry | None:
		async with self.LOCK:
			self._expire_locked()
			return self.index.get(key)

	async def get_or_compute(self, key: str, factory: Callable[[], Awaitable[T]]) -> T:
		async with self.LOCK:
			self._expire_locked()
			entry = self.index.get(key)
			if entry is not None:
				return entry.obj
			value = await factory()
			self.index[key] = self.Entry(key, value)
			return value

LONG_RUNNING: tuple[asyncio.Task] = () # Set in main.py
CACHES: dict[str, Cache] = {
	"replay": Cache(),
	"news": Cache(),
	"units": Cache(),
	"localization": Cache(),
}

runtime_task: asyncio.Task = None
async def start():
	global runtime_task
	async def inner_loop():
		while True:
			try:
				tasks: list[Coroutine[Any, Any, None]] = []
				for cache in CACHES.values():
					tasks.append(cache.cleanup())
				await asyncio.gather(*tasks)
			except asyncio.CancelledError:
				return
			except Exception:
				_logger.exception("An exception occurred during cache cleanup")

			await asyncio.sleep(15*60)
	runtime_task = asyncio.create_task(inner_loop())
def get(key: str):
	return CACHES.get(key)
async def stop():
	global runtime_task, LONG_RUNNING
	for task in LONG_RUNNING:
		task.cancel()
	runtime_task.cancel()
	await asyncio.gather(runtime_task, *LONG_RUNNING, return_exceptions=True)
