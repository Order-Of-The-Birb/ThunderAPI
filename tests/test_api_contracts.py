from collections import deque
from contextlib import asynccontextmanager
from json import dumps
from struct import pack_into
from types import SimpleNamespace

import pytest

from utils import cache, connection
from utils.connection import network
from utils.connection.const import ServerPool
from utils.replayParser.const import battle_mode_name
from utils.replayParser.parser import Decompress

from .helpers import response_provider


@pytest.fixture
def login_response():
	return {"status": "OK", "jwt": "fixture-jwt", "token": "fixture-refresh", "user_id": "42", "token_exp": 3600}


async def login(client, result):
	credentials = {"email": "pilot@example.com", "password": "fixture-password"}

	async def provider(state):
		assert state == "init"
		return result

	async with response_provider(provider):
		response = await client.post("/v1/login", data = credentials)
	assert response.status_code == 200
	assert response.json()["status"] == "OK"
	assert response.json()["user_id"] == "42"
	return response.json()["token"]


@pytest.mark.usefixtures("login_db")
async def test_relogin_replaces_token_and_remove_revokes_current_token(api_client, login_response):
	first = await login(api_client, login_response)
	second = await login(api_client, login_response)
	assert first != second

	for headers in ({}, {"Authorization": f"Bearer {first}"}):
		response = await api_client.delete("/v1/remove", headers = headers)
		assert response.status_code == 401

	current = {"Authorization": f"Bearer {second}"}
	response = await api_client.delete("/v1/remove", headers = current)
	assert response.status_code == 200
	assert response.json() == {"success": True}
	assert (await api_client.delete("/v1/remove", headers = current)).status_code == 401


@pytest.mark.usefixtures("login_db")
async def test_market_orders_filter_convert_and_report_cancel_failure(api_client, login_response, monkeypatch):
	token = await login(api_client, login_response)
	headers = {"Authorization": f"Bearer {token}"}
	order = {"id": "9007199254740993", "pairId": 2, "market": "fixture-item", "localPrice": 12345, "time": 1700000000}
	orders = {
		"success": True,
		"response": [
			order | {"type": "SELL", "amount": 2},
			order | {"id": "10", "type": "BUY", "amount": 1},
		]
	}
	cancellation_attempts = []

	@asynccontextmanager
	async def market_request(method, url, return_type, *, data, **kwargs):
		assert method == "POST"
		assert return_type == network.ReturnType.BIN
		assert data["token"] == login_response["jwt"]
		assert data["uidHint"] == "42"
		if data["action"] == "cln_get_user_open_orders":
			assert url == "https://market.invalid/web"
			# This fixture covers JSON market replies. Binary BLK replies use the external decoder.
			yield dumps(orders).encode()
		else:
			assert data["action"] == "cancel_order"
			assert url == "https://market.invalid/market"
			cancellation_attempts.append(data["orderId"])
			yield b'{"response":{"success":false}}'

	monkeypatch.setattr(network, "request", market_request)
	monkeypatch.setattr(connection, "SERVER_URLS", {
		ServerPool.MARKET_WEB: "https://market.invalid/web",
		ServerPool.MARKET: "https://market.invalid/market",
	})

	response = await api_client.get("/v1/market/orders", params = {"orderType": "sell"}, headers = headers)
	assert response.status_code == 200
	assert response.json() == [{
		"market_hash": "fixture-item",
		"id": "9007199254740993",
		"type": "sell",
		"price": 1.2345,
		"timestamp": "2023-11-14T22:13:20Z",
		"amount": 2
	}]

	missing = await api_client.post("/v1/market/orders/11/cancel", headers = headers)
	assert missing.status_code == 404
	assert cancellation_attempts == []

	rejected = await api_client.post("/v1/market/orders/9007199254740993/cancel", headers = headers)
	assert rejected.status_code == 200
	assert rejected.json() == {"success": False}
	assert cancellation_attempts == [9007199254740993]


@pytest.fixture
def replay_part():
	header = bytearray(1234)
	pack_into("<II", header, 0, 0x1000ACE5, 101374)
	map_path = b"levels/fixture.bin"
	header[8:8 + len(map_path)] = map_path
	pack_into("<I", header, 684, len(header))
	header[688] = 0xA5
	pack_into("<Q", header, 732, 0xAB)
	return bytes(header) + b"fixture footer"


async def test_replay_routes_parse_footer_and_share_cache(api_client, monkeypatch, replay_part):
	parts = deque([("0000", 200), ("0005", 404), ("0004", 200)])
	downloads = []

	@asynccontextmanager
	async def replay_head(url, **kwargs):
		part, status_code = parts.popleft()
		assert url.endswith(f"/00000000000000ab/{part}.wrpl")
		yield SimpleNamespace(status = status_code)

	@asynccontextmanager
	async def replay_get(url, return_type, **kwargs):
		assert return_type == network.ReturnType.BIN
		downloads.append(url)
		yield replay_part

	async def decode_footer(data):
		assert data == b"fixture footer"
		footer = {
			"player": [{"userId": "42", "name": "Fixture Pilot", "team": 1, "shellIntgerceptions": 3}],
			"matchingInfo": {"42": {"crafts_info": {"0": {"name": "fixture_plane", "rank": 2, "mrank": 8}}}},
		}
		return SimpleNamespace(as_dict = lambda: footer)

	monkeypatch.setitem(cache.CACHES, "replay", cache.Cache())
	monkeypatch.setattr(network, "head", replay_head)
	monkeypatch.setattr(network, "get", replay_get)
	monkeypatch.setattr(Decompress, "async_init", decode_footer)

	full = await api_client.get("/v1/replay/AB")
	assert full.status_code == 200
	payload = full.json()
	assert payload["match_id"] == "171"
	assert payload["match"]["map"] == "levels/fixture.bin"
	assert payload["match"]["difficulty"] == "realistic"
	results = payload["results"]
	assert results["spectators"] == results["team2"] == {}
	assert list(results["team1"]) == ["42"]
	player = results["team1"]["42"]
	assert player["nickname"] == "Fixture Pilot"
	assert player["stats"]["ammo_interceptions"] == 3
	assert player["lineup"] == {"vehicles": {"fixture_plane": {"rank": 2, "battlerating": 3.7}}, "max_br": 3.7}

	for endpoint, key in (("match", "match"), ("teams", "results")):
		response = await api_client.get(f"/v1/replay/ab/{endpoint}")
		assert response.status_code == 200
		assert response.json() == payload[key]

	assert not parts
	assert len(downloads) == 1
	assert downloads[0].endswith("/00000000000000ab/0004.wrpl")


async def test_replay_rejects_invalid_id_and_returns_not_found_for_missing_first_part(api_client, monkeypatch):
	probes = []

	@asynccontextmanager
	async def missing_part(url, **kwargs):
		probes.append(url)
		yield SimpleNamespace(status = 404)

	monkeypatch.setitem(cache.CACHES, "replay", cache.Cache())
	monkeypatch.setattr(network, "head", missing_part)

	assert (await api_client.get("/v1/replay/invalid")).status_code == 422
	assert probes == []

	missing = await api_client.get("/v1/replay/AB")
	assert missing.status_code == 404
	assert missing.json() == {"detail": "Replay could not be found"}
	assert len(probes) == 1
	assert probes[0].endswith("/00000000000000ab/0000.wrpl")


def test_battle_mode_name_detects_enduring_confrontation_from_mission_file():
	assert (
		battle_mode_name(
			"test",
			"air_denmark_I2M",
			"gamedata/missions/cta/planes/enduring_confrontation/air_denmark_i2m.blk",
		)
		== "enduring_confrontation"
	)
	assert battle_mode_name("air_ground_dom", "avg_poland_dom") == "domination"
	assert battle_mode_name("", "avg_poland_conq") == "conquest"
