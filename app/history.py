from __future__ import annotations

from collections import deque
from typing import Any


class RequestHistory:
    def __init__(self, max_size: int = 50) -> None:
        self._store: deque[dict[str, Any]] = deque(maxlen=max_size)

    def record(self, query: str, result: dict[str, Any], session_id: str | None = None) -> None:
        self._store.append({
            "request_id": result.get("request_id"),
            "session_id": session_id,
            "query": query,
            "intent": result.get("intent"),
            "confidence": result.get("confidence"),
            "planner_rationale": result.get("planner_rationale"),
            "used_capabilities": result.get("used_capabilities", []),
            "summary": result.get("summary"),
            "execution_ms": result.get("execution_ms"),
            "had_errors": bool(result.get("errors")),
        })

    def all(self) -> list[dict[str, Any]]:
        return list(reversed(self._store))

    def get_by_id(self, request_id: str) -> dict[str, Any] | None:
        for entry in self._store:
            if entry.get("request_id") == request_id:
                return entry
        return None

    def by_session(self, session_id: str) -> list[dict[str, Any]]:
        return [e for e in reversed(self._store) if e.get("session_id") == session_id]

    def clear(self) -> None:
        self._store.clear()
