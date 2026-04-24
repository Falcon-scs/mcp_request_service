from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CapabilityMeta:
    name: str
    description: str
    actions: tuple[str, ...]


class Capability(ABC):
    meta: CapabilityMeta

    @abstractmethod
    def execute(self, query: str) -> dict[str, Any]:
        raise NotImplementedError

