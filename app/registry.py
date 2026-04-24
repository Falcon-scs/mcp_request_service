from __future__ import annotations

from .capabilities.base import Capability
from .capabilities.calculator import CalculatorCapability
from .capabilities.currency import CurrencyCapability
from .capabilities.docs import DocsCapability
from .capabilities.notes import NotesCapability
from .capabilities.timezone import TimezoneCapability
from .capabilities.weather import WeatherCapability


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, Capability] = {
            "weather": WeatherCapability(),
            "notes": NotesCapability(),
            "docs": DocsCapability(),
            "calculator": CalculatorCapability(),
            "currency": CurrencyCapability(),
            "timezone": TimezoneCapability(),
        }

    def get(self, name: str) -> Capability:
        if name not in self._capabilities:
            raise KeyError(f"Unknown capability: {name!r}")
        return self._capabilities[name]

    def all(self) -> dict[str, Capability]:
        return self._capabilities

    def names(self) -> list[str]:
        return list(self._capabilities.keys())

