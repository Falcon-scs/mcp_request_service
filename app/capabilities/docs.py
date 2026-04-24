from __future__ import annotations

import math
import re
from typing import Any

from .base import Capability, CapabilityMeta

DOCS = [
    {"title": "MCP Quickstart", "snippet": "Start by defining resources, tools, and permissions."},
    {"title": "Service Design Guide", "snippet": "Use adapter layers to isolate third-party integrations."},
    {"title": "Reliability Checklist", "snippet": "Use retries sparingly and enforce operation timeouts."},
    {"title": "Capability Extension Guide", "snippet": "Add a new capability by implementing the base class, registering in the registry, and adding an intent."},
    {"title": "Security Boundaries", "snippet": "Restrict which tools can run per request using a controlled execution plan."},
    {"title": "Planner Architecture", "snippet": "The planner uses token similarity to dynamically select capabilities without hardcoded conditions."},
]


def _tf_idf_score(query_tokens: list[str], doc_tokens: list[str], all_docs_tokens: list[list[str]]) -> float:
    score = 0.0
    n = len(all_docs_tokens)
    for term in set(query_tokens):
        tf = doc_tokens.count(term) / max(len(doc_tokens), 1)
        df = sum(1 for d in all_docs_tokens if term in d)
        idf = math.log((n + 1) / (df + 1)) + 1
        score += tf * idf
    return score


class DocsCapability(Capability):
    meta = CapabilityMeta(
        name="docs",
        description="Search knowledge documents and return relevant snippets.",
        actions=("search_docs",),
    )

    def execute(self, query: str) -> dict[str, Any]:
        q_tokens = re.findall(r"[a-z0-9]+", query.lower())
        all_tokens = [re.findall(r"[a-z0-9]+", d["snippet"].lower()) for d in DOCS]
        scored = [
            (_tf_idf_score(q_tokens, doc_tokens, all_tokens), doc)
            for doc_tokens, doc in zip(all_tokens, DOCS)
        ]
        scored.sort(key=lambda x: x[0], reverse=True)
        results = [
            {"title": doc["title"], "snippet": doc["snippet"], "relevance_score": round(score, 4)}
            for score, doc in scored
            if score > 0
        ]
        return {"results": results[:3], "total_docs": len(DOCS)}
