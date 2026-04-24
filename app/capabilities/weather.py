from __future__ import annotations

import re
from typing import Any

from .base import Capability, CapabilityMeta


class WeatherCapability(Capability):
    meta = CapabilityMeta(
        name="weather",
        description="Get weather outlook for a city or location.",
        actions=("lookup_weather",),
    )

    def execute(self, query: str) -> dict[str, Any]:
        city_match = re.search(
            r"\b(?:in|for)\s+([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)",
            query,
        )
        city = city_match.group(1).strip() if city_match else "your location"
        return {"city": city, "forecast": "Partly cloudy", "temperature_c": 23}
