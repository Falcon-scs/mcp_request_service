from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .history import RequestHistory
from .middleware import RequestLoggingMiddleware
from .models import StructuredResponse, UserRequest
from .planner import RequestPlanner
from .registry import CapabilityRegistry
from .service import RequestService

app = FastAPI(
    title="MCP-Based Request Processing Service (POC)",
    description="Processes user requests by dynamically routing to MCP-backed capabilities.",
    version="1.3.0",
)

app.add_middleware(RequestLoggingMiddleware)

registry = CapabilityRegistry()
planner = RequestPlanner(registry=registry, config_path="config/intents.json")
service = RequestService(planner=planner, registry=registry)
history = RequestHistory(max_size=100)


# ---------------------------------------------------------------------------
# Meta
# ---------------------------------------------------------------------------

@app.get("/health", response_model=StructuredResponse, tags=["meta"])
def health() -> StructuredResponse:
    return StructuredResponse(
        status="success",
        data={"service": "ok", "version": "1.3.0", "capabilities": registry.names()},
        errors=[],
    )


@app.get("/capabilities", response_model=StructuredResponse, tags=["meta"])
def list_capabilities() -> StructuredResponse:
    caps = [
        {
            "name": cap.meta.name,
            "description": cap.meta.description,
            "actions": list(cap.meta.actions),
        }
        for cap in registry.all().values()
    ]
    return StructuredResponse(status="success", data={"capabilities": caps}, errors=[])


@app.get("/intents", response_model=StructuredResponse, tags=["meta"])
def list_intents() -> StructuredResponse:
    return StructuredResponse(
        status="success",
        data={"intents": planner.config["intents"], "count": len(planner.config["intents"])},
        errors=[],
    )


@app.post("/intents/reload", response_model=StructuredResponse, tags=["meta"])
def reload_intents() -> StructuredResponse:
    """Hot-reload intents.json from disk without restarting the service."""
    count = planner.reload()
    return StructuredResponse(
        status="success",
        data={"reloaded": True, "intent_count": count},
        errors=[],
    )


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

@app.get("/history", response_model=StructuredResponse, tags=["history"])
def get_history() -> StructuredResponse:
    all_records = history.all()
    return StructuredResponse(
        status="success",
        data={"requests": all_records, "count": len(all_records)},
        errors=[],
    )


@app.get("/history/{request_id}", response_model=StructuredResponse, tags=["history"])
def get_history_by_id(request_id: str) -> StructuredResponse:
    entry = history.get_by_id(request_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"No request found with id={request_id!r}")
    return StructuredResponse(status="success", data=entry, errors=[])


@app.get("/history/session/{session_id}", response_model=StructuredResponse, tags=["history"])
def get_history_by_session(session_id: str) -> StructuredResponse:
    entries = history.by_session(session_id)
    return StructuredResponse(
        status="success",
        data={"requests": entries, "count": len(entries)},
        errors=[],
    )


@app.delete("/history", response_model=StructuredResponse, tags=["history"])
def clear_history() -> StructuredResponse:
    history.clear()
    return StructuredResponse(status="success", data={"cleared": True}, errors=[])


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------

@app.post("/request", response_model=StructuredResponse, tags=["core"])
def process_request(payload: UserRequest) -> StructuredResponse:
    query = payload.query.strip()
    try:
        data = service.handle(
            query=query,
            capabilities_hint=payload.capabilities_hint or None,
            session_id=payload.session_id,
        )
        history.record(query, data, session_id=payload.session_id)
        cap_errors = data.pop("errors", [])
        overall_status = "partial" if cap_errors else "success"
        return StructuredResponse(status=overall_status, data=data, errors=cap_errors)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        return StructuredResponse(status="error", data={}, errors=[str(exc)])
