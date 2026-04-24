"""Unit tests for the RequestPlanner."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from app.planner import RequestPlanner
from app.registry import CapabilityRegistry


@pytest.fixture()
def registry():
    return CapabilityRegistry()


@pytest.fixture()
def planner(registry, tmp_path):
    config = {
        "intents": [
            {
                "name": "weather_lookup",
                "description": "Need weather or forecast details for a place.",
                "capabilities": ["weather"],
                "examples": ["What is the weather in Seattle?"],
            },
            {
                "name": "math_calculation",
                "description": "Evaluate a mathematical expression or perform arithmetic.",
                "capabilities": ["calculator"],
                "examples": ["Calculate 15 * 23 + 7.", "What is 2 raised to power 10?"],
            },
            {
                "name": "currency_conversion",
                "description": "Convert an amount from one currency to another.",
                "capabilities": ["currency"],
                "examples": ["Convert 500 USD to EUR.", "How much is 1000 yen in dollars?"],
            },
        ]
    }
    cfg_file = tmp_path / "intents.json"
    cfg_file.write_text(json.dumps(config), encoding="utf-8")
    return RequestPlanner(registry=registry, config_path=str(cfg_file))


class TestRequestPlanner:
    def test_weather_intent_selected(self, planner):
        plan = planner.plan("What is the weather in London?")
        assert "weather" in plan.capabilities

    def test_calculator_intent_selected(self, planner):
        plan = planner.plan("calculate 10 + 5")
        assert "calculator" in plan.capabilities

    def test_currency_intent_selected(self, planner):
        plan = planner.plan("convert 200 USD to EUR")
        assert "currency" in plan.capabilities

    def test_plan_has_score(self, planner):
        plan = planner.plan("weather in Tokyo")
        assert 0.0 <= plan.score <= 1.0

    def test_plan_has_rationale(self, planner):
        plan = planner.plan("anything at all")
        assert plan.rationale in ("intent_similarity", "capability_fallback")

    def test_plan_has_intent(self, planner):
        plan = planner.plan("forecast for Miami")
        assert isinstance(plan.intent, str) and len(plan.intent) > 0
