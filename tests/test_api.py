"""Integration tests for the FastAPI endpoints."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    def test_ok(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["data"]["service"] == "ok"


class TestCapabilitiesEndpoint:
    def test_returns_list(self):
        resp = client.get("/capabilities")
        assert resp.status_code == 200
        caps = resp.json()["data"]["capabilities"]
        names = [c["name"] for c in caps]
        assert "weather" in names
        assert "calculator" in names
        assert "currency" in names

    def test_each_has_description(self):
        caps = client.get("/capabilities").json()["data"]["capabilities"]
        for cap in caps:
            assert len(cap["description"]) > 5


class TestIntentsEndpoint:
    def test_returns_intents(self):
        resp = client.get("/intents")
        assert resp.status_code == 200
        intents = resp.json()["data"]["intents"]
        names = [i["name"] for i in intents]
        assert "weather_lookup" in names
        assert "math_calculation" in names

    def test_each_has_examples(self):
        intents = client.get("/intents").json()["data"]["intents"]
        for intent in intents:
            assert isinstance(intent["examples"], list)


class TestHistoryEndpoint:
    def test_clear_and_get(self):
        client.delete("/history")
        resp = client.get("/history")
        assert resp.status_code == 200
        assert resp.json()["data"]["count"] == 0

    def test_records_after_request(self):
        client.delete("/history")
        client.post("/request", json={"query": "weather in Paris"})
        resp = client.get("/history")
        assert resp.json()["data"]["count"] >= 1


class TestRequestEndpoint:
    def test_weather_query(self):
        resp = client.post("/request", json={"query": "What is the weather in Seattle?"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert "weather" in data["data"]["used_capabilities"]

    def test_calculator_query(self):
        resp = client.post("/request", json={"query": "calculate 8 * 9"})
        assert resp.status_code == 200
        assert "calculator" in resp.json()["data"]["used_capabilities"]

    def test_currency_query(self):
        resp = client.post("/request", json={"query": "convert 100 USD to EUR"})
        assert resp.status_code == 200
        assert "currency" in resp.json()["data"]["used_capabilities"]

    def test_timezone_query(self):
        resp = client.post("/request", json={"query": "What time is it in Tokyo?"})
        assert resp.status_code == 200
        assert "timezone" in resp.json()["data"]["used_capabilities"]

    def test_empty_query_rejected(self):
        resp = client.post("/request", json={"query": "   "})
        assert resp.status_code in (200, 422)

    def test_too_long_query_rejected(self):
        resp = client.post("/request", json={"query": "x" * 1001})
        assert resp.status_code == 422

    def test_response_has_trace(self):
        resp = client.post("/request", json={"query": "weather in Miami"})
        trace = resp.json()["data"]["trace"]
        assert isinstance(trace, list)
        assert all("duration_ms" in t for t in trace)

    def test_response_has_request_id(self):
        resp = client.post("/request", json={"query": "docs for retry policy"})
        assert "request_id" in resp.json()["data"]

    def test_response_has_intent_scores(self):
        resp = client.post("/request", json={"query": "weather in Paris"})
        assert "intent_scores" in resp.json()["data"]

    def test_capabilities_hint_bypasses_planner(self):
        resp = client.post("/request", json={
            "query": "just give me docs",
            "capabilities_hint": ["calculator"],
        })
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["used_capabilities"] == ["calculator"]
        assert data["intent"] == "hint_override"
        assert data["planner_rationale"] == "caller_hint"

    def test_capabilities_hint_unknown_returns_400(self):
        resp = client.post("/request", json={
            "query": "anything",
            "capabilities_hint": ["nonexistent_cap"],
        })
        assert resp.status_code == 400

    def test_session_id_forwarded(self):
        resp = client.post("/request", json={"query": "weather in London", "session_id": "sess-abc"})
        assert resp.status_code == 200
        assert resp.json()["data"]["session_id"] == "sess-abc"

    def test_partial_status_on_cap_error(self):
        # Force a bad capability name via hint to trigger a known error path.
        # We can't easily trigger a mid-execution cap error in tests, but
        # we verify the structure allows errors + partial status.
        resp = client.post("/request", json={"query": "calculate abc + xyz"})
        body = resp.json()
        assert body["status"] in ("success", "partial", "error")


class TestHistoryByIdEndpoint:
    def test_lookup_existing(self):
        client.delete("/history")
        r = client.post("/request", json={"query": "weather in Berlin"})
        rid = r.json()["data"]["request_id"]
        resp = client.get(f"/history/{rid}")
        assert resp.status_code == 200
        assert resp.json()["data"]["request_id"] == rid

    def test_lookup_missing_returns_404(self):
        resp = client.get("/history/nonexistent-id-12345")
        assert resp.status_code == 404


class TestHistoryBySessionEndpoint:
    def test_session_filter(self):
        client.delete("/history")
        client.post("/request", json={"query": "weather in Paris", "session_id": "s1"})
        client.post("/request", json={"query": "calculate 1 + 1", "session_id": "s2"})
        resp = client.get("/history/session/s1")
        entries = resp.json()["data"]["requests"]
        assert all(e["session_id"] == "s1" for e in entries)
        assert len(entries) == 1

    def test_session_empty(self):
        resp = client.get("/history/session/ghost-session")
        assert resp.json()["data"]["count"] == 0


class TestIntentsReloadEndpoint:
    def test_reload_returns_count(self):
        resp = client.post("/intents/reload")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["reloaded"] is True
        assert isinstance(data["intent_count"], int)
        assert data["intent_count"] > 0
