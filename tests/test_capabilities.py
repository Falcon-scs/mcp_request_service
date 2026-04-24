"""Unit tests for individual capabilities."""
from __future__ import annotations

import pytest

from app.capabilities.calculator import CalculatorCapability
from app.capabilities.currency import CurrencyCapability
from app.capabilities.docs import DocsCapability
from app.capabilities.notes import NotesCapability
from app.capabilities.timezone import TimezoneCapability
from app.capabilities.weather import WeatherCapability


# ---------------------------------------------------------------------------
# Weather
# ---------------------------------------------------------------------------

class TestWeatherCapability:
    cap = WeatherCapability()

    def test_known_city(self):
        result = self.cap.execute("What is the weather in London?")
        assert result["city"] == "London"
        assert "forecast" in result

    def test_unknown_city(self):
        result = self.cap.execute("weather in AtlantisCity")
        assert result["city"] == "AtlantisCity"
        assert "forecast" in result

    def test_no_city_falls_back(self):
        result = self.cap.execute("I wonder what the weather is")
        assert "city" in result


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------

class TestNotesCapability:
    cap = NotesCapability()

    def test_returns_list(self):
        result = self.cap.execute("Show MCP notes")
        assert isinstance(result["notes"], list)

    def test_topic_match(self):
        result = self.cap.execute("deployment notes")
        assert any("deploy" in n["note"].lower() for n in result["notes"])

    def test_content_search(self):
        # "circuit" appears in reliability notes but query doesn't say "reliability"
        result = self.cap.execute("tell me about circuit breakers")
        assert any("circuit" in n["note"].lower() for n in result["notes"])

    def test_matched_topics_returned(self):
        result = self.cap.execute("mcp notes")
        assert "matched_topics" in result

    def test_no_match_returns_fallback(self):
        result = self.cap.execute("xyzzy foobar quux")
        assert len(result["notes"]) >= 1


# ---------------------------------------------------------------------------
# Docs
# ---------------------------------------------------------------------------

class TestDocsCapability:
    cap = DocsCapability()

    def test_returns_results(self):
        result = self.cap.execute("retries and timeout best practices")
        assert isinstance(result["results"], list)

    def test_relevance_score_present(self):
        result = self.cap.execute("adapter layers")
        for r in result["results"]:
            assert "relevance_score" in r

    def test_total_docs(self):
        result = self.cap.execute("anything")
        assert "total_docs" in result


# ---------------------------------------------------------------------------
# Calculator
# ---------------------------------------------------------------------------

class TestCalculatorCapability:
    cap = CalculatorCapability()

    def test_basic_addition(self):
        result = self.cap.execute("calculate 3 + 4")
        assert result["result"] == 7.0

    def test_multiplication(self):
        result = self.cap.execute("what is 6 * 7")
        assert result["result"] == 42.0

    def test_power(self):
        result = self.cap.execute("2 ^ 10")
        assert result["result"] == 1024.0

    def test_complex_expression(self):
        result = self.cap.execute("compute 100 / 4 - 3")
        assert result["result"] == pytest.approx(22.0)

    def test_invalid_expression_raises(self):
        with pytest.raises(ValueError):
            self.cap.execute("no expression here abc")


# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------

class TestCurrencyCapability:
    cap = CurrencyCapability()

    def test_usd_to_eur(self):
        result = self.cap.execute("convert 100 USD to EUR")
        assert result["from"]["currency"] == "USD"
        assert result["to"]["currency"] == "EUR"
        assert result["to"]["amount"] == pytest.approx(92.0, rel=0.01)

    def test_alias_resolution(self):
        result = self.cap.execute("convert 500 dollars to yen")
        assert result["from"]["currency"] == "USD"
        assert result["to"]["currency"] == "JPY"

    def test_unknown_currency_raises(self):
        with pytest.raises(ValueError):
            self.cap.execute("convert 100 DOGE to USD")

    def test_rate_present(self):
        result = self.cap.execute("100 EUR to GBP")
        assert "rate" in result


# ---------------------------------------------------------------------------
# Timezone
# ---------------------------------------------------------------------------

class TestTimezoneCapability:
    cap = TimezoneCapability()

    def test_known_city(self):
        result = self.cap.execute("What time is it in Tokyo?")
        assert result["location"].lower() == "tokyo"
        assert result["utc_offset_hours"] == 9

    def test_timezone_abbreviation(self):
        result = self.cap.execute("What is the current time in PST?")
        assert result["utc_offset_hours"] == -8

    def test_utc_fallback_for_unknown(self):
        result = self.cap.execute("time in AtlantisCity")
        assert result["utc_offset_hours"] == 0

    def test_time_format(self):
        result = self.cap.execute("time in London")
        # Should match YYYY-MM-DD HH:MM:SS
        import re
        assert re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", result["time"])

    def test_day_of_week_present(self):
        result = self.cap.execute("current time in Seoul")
        assert result["day_of_week"] in {
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
        }
