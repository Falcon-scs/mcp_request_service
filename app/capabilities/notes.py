from __future__ import annotations

import re
from typing import Any

from .base import Capability, CapabilityMeta

NOTES_DB: dict[str, list[str]] = {
    "mcp": [
        "MCP allows tools/resources to be integrated with clear boundaries.",
        "Capability registries make adding new integrations easier.",
        "Each capability must declare its name, description, and supported actions.",
    ],
    "deployment": [
        "Deploy with health checks and timeout boundaries for external calls.",
        "Log request IDs for debugging multi-step deployment workflows.",
        "Use blue-green deployments to reduce rollback risk in production.",
    ],
    "reliability": [
        "Retry logic should be bounded with exponential backoff.",
        "Circuit breakers prevent cascading failures in distributed systems.",
        "Always set per-request timeouts to prevent hanging calls.",
    ],
    "security": [
        "Enforce controlled execution: only invoke capabilities listed in the plan.",
        "Validate all user inputs at the API boundary before routing.",
        "Use short-lived tokens and rotate API keys periodically.",
    ],
    "performance": [
        "Cache repeated identical queries at the service boundary.",
        "Profile capability execution times using the trace field in responses.",
        "Use async I/O when capabilities involve network or disk operations.",
    ],
    "testing": [
        "Unit-test each capability independently using mocked inputs.",
        "Integration tests should cover planner routing, not just capability logic.",
        "Use the TestClient from httpx to test FastAPI endpoints without a live server.",
    ],
}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _note_relevance(query_tokens: list[str], note: str) -> int:
    """Return count of query tokens that appear in the note text."""
    note_tokens = set(_tokenize(note))
    return sum(1 for t in query_tokens if t in note_tokens)


class NotesCapability(Capability):
    meta = CapabilityMeta(
        name="notes",
        description="Retrieve internal notes by topic or keyword. Searches note content.",
        actions=("retrieve_notes",),
    )

    def execute(self, query: str) -> dict[str, Any]:
        q = query.lower()
        q_tokens = _tokenize(q)
        hits: list[dict[str, Any]] = []

        for topic, notes in NOTES_DB.items():
            topic_match = topic in q
            for note in notes:
                relevance = _note_relevance(q_tokens, note)
                if topic_match or relevance >= 1:
                    hits.append({"topic": topic, "note": note, "relevance": relevance + (5 if topic_match else 0)})

        # Sort by relevance descending, return top results.
        hits.sort(key=lambda h: h["relevance"], reverse=True)
        top = hits[:6]

        if not top:
            return {
                "notes": [{"topic": "general", "note": "No matching notes found. Try a different keyword.", "relevance": 0}],
                "matched_topics": [],
            }

        matched_topics = sorted({h["topic"] for h in top})
        return {
            "notes": [{"topic": h["topic"], "note": h["note"]} for h in top],
            "matched_topics": matched_topics,
        }
