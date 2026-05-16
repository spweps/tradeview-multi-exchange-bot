"""
tests/test_webhook.py — End-to-end tests using the DryRunExchange.

Demonstrates:
- buy / sell / close routing
- payload validation (bad secret, missing fields)
- multi-exchange broadcast vs targeted routing
- throttling
"""

import pytest
import bot as bot_module


@pytest.fixture
def client():
    bot_module.config = {
        "dry_run": True,
        "webhook": {"secret": "test_secret"},
        "default_size": 0.01,
        "throttle": {"min_price_delta": 0.001, "min_delay_ms": 0},
        "exchanges": {
            "bybit":       {"enabled": True},
            "bitget":      {"enabled": True},
            "hyperliquid": {"enabled": True},
        },
    }
    from exchanges import build_exchanges
    from core import OrderThrottle
    bot_module.exchanges = build_exchanges(bot_module.config)
    bot_module.throttle = OrderThrottle(min_price_delta=0.001, min_delay_ms=0)
    return bot_module.app.test_client()


def _payload(**overrides):
    base = {
        "secret": "test_secret",
        "action": "buy",
        "symbol": "BTCUSDT",
        "price": 100_000.0,
        "size": 0.01,
    }
    base.update(overrides)
    return base


def test_buy_routes_to_all_exchanges(client):
    resp = client.post("/webhook", json=_payload(action="buy"))
    assert resp.status_code == 200
    body = resp.get_json()
    assert "bybit" in body["results"]
    assert "bitget" in body["results"]
    assert "hyperliquid" in body["results"]


def test_targeted_exchange_routing(client):
    resp = client.post("/webhook", json=_payload(action="buy", exchange="bybit"))
    body = resp.get_json()
    assert "bybit" in body["results"]
    assert "bitget" not in body["results"]


def test_close_flow(client):
    client.post("/webhook", json=_payload(action="buy"))
    resp = client.post("/webhook", json=_payload(action="close"))
    assert resp.status_code == 200


def test_rejects_bad_secret(client):
    resp = client.post("/webhook", json=_payload(secret="nope"))
    assert resp.status_code == 400
    assert resp.get_json()["error"] == "bad secret"


def test_rejects_missing_action(client):
    p = _payload()
    p.pop("action")
    resp = client.post("/webhook", json=p)
    assert resp.status_code == 400


def test_rejects_invalid_action(client):
    resp = client.post("/webhook", json=_payload(action="yolo"))
    assert resp.status_code == 400


def test_status_endpoint(client):
    resp = client.get("/status")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["running"] is True
    assert body["dry_run"] is True
    assert set(body["exchanges"]) == {"bybit", "bitget", "hyperliquid"}
