from os import environ
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest_asyncio
from httpx import ASGITransport, AsyncClient


def pytest_configure(config):
	# config chooses the tool paths and bind address at import time.
	environ["DEBUG_MODE"] = "1"
	import config as runtime

	data_dir = TemporaryDirectory(prefix = "thunderapi-tests-")
	config.add_cleanup(data_dir.cleanup)
	data_path = Path(data_dir.name)
	runtime.VEHICLES = data_path / "vehicles"
	runtime.USERS_DB.DB = data_path / "users.db"
	runtime.USERS_DB.KEY = data_path / "users.key"
	runtime.USERS_DB.MACHINE_ID = data_path / "machine.id"


@pytest_asyncio.fixture(autouse = True)
async def _autostart_network(monkeypatch):
	from utils.connection import network

	async def unexpected_request(*args, **kwargs):
		raise AssertionError("Tests must stub upstream HTTP requests")

	# aiohttp's request() and head() both call _request before opening a connection.
	monkeypatch.setattr(network.ClientSession, "_request", unexpected_request)
	await network.start()
	try:
		yield
	finally:
		await network.close()


@pytest_asyncio.fixture
async def api_client(monkeypatch):
	from main import app

	monkeypatch.setattr(app.state.limiter, "enabled", False)
	# ASGITransport serves requests without starting the production lifespan.
	async with AsyncClient(transport = ASGITransport(app = app), base_url = "http://testserver") as client:
		yield client


@pytest_asyncio.fixture
async def login_db(tmp_path, monkeypatch):
	from config import USERS_DB
	from utils import users_auth

	monkeypatch.setattr(USERS_DB, "DB", tmp_path / "users.db")
	monkeypatch.setattr(users_auth, "_auth_used_cache", {})
	await users_auth._init_db()
