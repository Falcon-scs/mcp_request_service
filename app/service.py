from __future__ import annotations

import time
import uuid
from typing import Any

from .planner import Plan, RequestPlanner
from .registry import CapabilityRegistry


class RequestService:
    def __init__(self, planner: RequestPlanner, registry: CapabilityRegistry) -> None:
        self.planner = planner
        self.registry = registry

    def handle(
        self,
        query: str,
        capabilities_hint: list[str] | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        start = time.perf_counter()

        if capabilities_hint:
            unknown = [c for c in capabilities_hint if c not in self.registry.all()]
            if unknown:
                raise ValueError(f"Unknown capabilities in hint: {unknown}")
            plan = Plan(
                intent="hint_override",
                capabilities=list(capabilities_hint),
                score=1.0,
                rationale="caller_hint",
            )
        else:
            plan = self.planner.plan(query)

        results: dict[str, Any] = {}
        errors: list[str] = []
        trace: list[dict[str, Any]] = []

        for cap_name in plan.capabilities:
            cap_start = time.perf_counter()
            try:
                cap = self.registry.get(cap_name)
                results[cap_name] = cap.execute(query)
                cap_ms = round((time.perf_counter() - cap_start) * 1000, 2)
                trace.append({"capability": cap_name, "status": "success", "duration_ms": cap_ms})
            except Exception as exc:  # noqa: BLE001
                cap_ms = round((time.perf_counter() - cap_start) * 1000, 2)
                errors.append(f"{cap_name}: {exc}")
                trace.append({"capability": cap_name, "status": "error", "error": str(exc), "duration_ms": cap_ms})

        total_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "request_id": str(uuid.uuid4()),
            "session_id": session_id,
            "intent": plan.intent,
            "confidence": round(plan.score, 3),
            "planner_rationale": plan.rationale,
            "intent_scores": plan.intent_scores,
            "used_capabilities": plan.capabilities,
            "results": results,
            "errors": errors,
            "summary": self._summarize(results),
            "execution_ms": total_ms,
            "trace": trace,
        }

    @staticmethod
    def _summarize(results: dict[str, Any]) -> str:
        parts = []
        if "weather" in results:
            w = results["weather"]
            parts.append(f"Weather in {w['city']}: {w['forecast']} ({w['temperature_c']}C)")
        if "timezone" in results:
            tz = results["timezone"]
            parts.append(f"Time in {tz['location']}: {tz['time']} ({tz['timezone']})")
        if "notes" in results:
            n = results["notes"]
            parts.append(f"Found {len(n['notes'])} note(s) on: {', '.join(n.get('matched_topics', []))}")
        if "docs" in results:
            parts.append(f"Found {len(results['docs']['results'])} doc(s)")
        if "calculator" in results:
            c = results["calculator"]
            parts.append(f"{c['expression']} = {c['result']}")
        if "currency" in results:
            c = results["currency"]
            parts.append(f"{c['from']['amount']} {c['from']['currency']} = {c['to']['amount']} {c['to']['currency']}")
        return " | ".join(parts) if parts else "No data returned."
