from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from .registry import CapabilityRegistry

# Common English stop-words that add noise to cosine similarity.
_STOP_WORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "me", "my", "i",
    "you", "your", "we", "our", "they", "their", "it", "its", "this",
    "that", "what", "which", "who", "how", "give", "get", "need", "want",
    "show", "find", "tell", "please", "just", "also", "any", "some",
})


@dataclass
class Plan:
    intent: str
    capabilities: list[str]
    score: float
    rationale: str
    # Per-intent similarity scores kept for diagnostics.
    intent_scores: dict[str, float] = field(default_factory=dict)


def _tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP_WORDS]


def _cosine(a_tokens: list[str], b_tokens: list[str]) -> float:
    if not a_tokens or not b_tokens:
        return 0.0
    a_counts: dict[str, int] = {}
    b_counts: dict[str, int] = {}
    for token in a_tokens:
        a_counts[token] = a_counts.get(token, 0) + 1
    for token in b_tokens:
        b_counts[token] = b_counts.get(token, 0) + 1
    terms = set(a_counts) | set(b_counts)
    dot = sum(a_counts.get(t, 0) * b_counts.get(t, 0) for t in terms)
    a_norm = math.sqrt(sum(v * v for v in a_counts.values()))
    b_norm = math.sqrt(sum(v * v for v in b_counts.values()))
    if a_norm == 0 or b_norm == 0:
        return 0.0
    return dot / (a_norm * b_norm)


class RequestPlanner:
    def __init__(self, registry: CapabilityRegistry, config_path: str) -> None:
        self.registry = registry
        self._config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> dict:
        return json.loads(self._config_path.read_text(encoding="utf-8"))

    def reload(self) -> int:
        """Hot-reload intents config from disk. Returns number of intents loaded."""
        self.config = self._load_config()
        return len(self.config["intents"])

    def plan(self, query: str) -> Plan:
        q_tokens = _tokenize(query)
        scored_intents: list[tuple[float, dict]] = []

        for intent in self.config["intents"]:
            intent_text = " ".join([intent["description"], *intent.get("examples", [])])
            score = _cosine(q_tokens, _tokenize(intent_text))
            scored_intents.append((score, intent))

        scored_intents.sort(key=lambda x: x[0], reverse=True)
        best_score, best_intent = scored_intents[0]
        intent_scores = {intent["name"]: round(score, 4) for score, intent in scored_intents}

        # Blend compatible intents when more than one has meaningful signal.
        combined_capabilities: list[str] = []
        for score, intent in scored_intents[:3]:
            if score < 0.12:
                continue
            for capability in intent["capabilities"]:
                if capability not in combined_capabilities:
                    combined_capabilities.append(capability)

        if best_score >= 0.08:
            return Plan(
                intent=best_intent["name"],
                capabilities=combined_capabilities or list(best_intent["capabilities"]),
                score=best_score,
                rationale="intent_similarity",
                intent_scores=intent_scores,
            )

        # Fallback: choose closest single capability from metadata, still controlled.
        cap_scores: list[tuple[float, str]] = []
        for name, cap in self.registry.all().items():
            meta_text = " ".join([cap.meta.description, *cap.meta.actions])
            cap_scores.append((_cosine(q_tokens, _tokenize(meta_text)), name))
        cap_scores.sort(reverse=True)
        return Plan(
            intent="single_fallback",
            capabilities=[cap_scores[0][1]],
            score=cap_scores[0][0],
            rationale="capability_fallback",
            intent_scores=intent_scores,
        )
