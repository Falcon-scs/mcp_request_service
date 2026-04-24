# MCP-Based Request Processing Service

A FastAPI backend service that accepts natural-language user requests and fulfills them by dynamically routing to one or more MCP-style capabilities. All capability backends are mocked for POC purposes.

---

## Architecture overview

```
POST /request
      │
      ▼
 UserRequest
 (query, capabilities_hint?, session_id?)
      │
      ├─ capabilities_hint provided?
      │       └─ Yes → skip planner, run hinted capabilities directly
      │
      └─ No → RequestPlanner
                  │  cosine similarity (stop-word filtered)
                  │  against intents in config/intents.json
                  ▼
              Plan (intent, capabilities[], score, rationale, intent_scores)
                  │
                  ▼
           RequestService
           ├─ execute each capability independently (errors are isolated)
           ├─ collect results + per-capability trace
           └─ write to RequestHistory
                  │
                  ▼
         StructuredResponse
         (status, data, errors[])
```

---

## Project structure

```
mcp_request_service/
├── requirements.txt              # Runtime: fastapi, uvicorn
├── requirements-dev.txt          # + pytest, httpx
├── config/
│   └── intents.json              # Intent → capability mappings (hot-reloadable)
├── app/
│   ├── main.py                   # FastAPI app, all route handlers
│   ├── models.py                 # Pydantic request/response models
│   ├── planner.py                # Cosine-similarity intent router
│   ├── registry.py               # Capability registry
│   ├── service.py                # Orchestrates plan → execution → trace
│   ├── history.py                # In-memory request history (last 100)
│   ├── middleware.py             # HTTP request logging middleware
│   └── capabilities/
│       ├── base.py               # Abstract base class + CapabilityMeta
│       ├── weather.py            # Weather lookup (mocked)
│       ├── notes.py              # Full-text notes search
│       ├── docs.py               # TF-IDF document search
│       ├── calculator.py         # Safe AST-based arithmetic
│       ├── currency.py           # Currency conversion (mocked rates)
│       └── timezone.py           # Current time by city / timezone
└── tests/
    ├── test_api.py               # Endpoint integration tests
    ├── test_capabilities.py      # Capability unit tests
    └── test_planner.py           # Planner routing tests
```

---

## Setup

```bash
pip install -r requirements.txt
```

Start the service:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Interactive API docs are available at `http://127.0.0.1:8000/docs`.

---

## Run tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

56 tests across unit, integration, and API layers — all pass in under 1 second.

---

## Capabilities

| Name | Description |
|---|---|
| `weather` | Returns forecast and temperature for a city (mocked) |
| `notes` | Full-text search across internal notes by topic and content keyword |
| `docs` | TF-IDF ranked search across knowledge documents |
| `calculator` | Evaluates arithmetic expressions safely using Python's AST (no `eval`) |
| `currency` | Converts amounts between 12 currencies using mocked exchange rates |
| `timezone` | Returns current local time for a city or timezone abbreviation |

---

## API reference

### `POST /request`

Process a user query.

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `query` | string | Yes | Natural-language request (3–1000 chars) |
| `capabilities_hint` | string[] | No | Pin specific capabilities, bypassing the planner |
| `session_id` | string | No | Opaque session identifier stored in history |

**Response body:**

```json
{
  "status": "success",
  "data": {
    "request_id": "a1b2c3d4-...",
    "session_id": null,
    "intent": "math_calculation",
    "confidence": 0.712,
    "planner_rationale": "intent_similarity",
    "intent_scores": {
      "math_calculation": 0.712,
      "currency_conversion": 0.091,
      "weather_lookup": 0.0
    },
    "used_capabilities": ["calculator"],
    "results": {
      "calculator": { "expression": "25 * 4 + 10", "result": 110.0 }
    },
    "summary": "25 * 4 + 10 = 110.0",
    "execution_ms": 1.4,
    "trace": [
      { "capability": "calculator", "status": "success", "duration_ms": 1.1 }
    ]
  },
  "errors": []
}
```

**`status` values:**

| Value | Meaning |
|---|---|
| `success` | All planned capabilities completed successfully |
| `partial` | At least one capability failed; partial results are still returned |
| `error` | The request could not be processed at all |

**`capabilities_hint` example** — skip the planner and run exactly the named capabilities:

```json
{
  "query": "50 * 3",
  "capabilities_hint": ["calculator"]
}
```

Returns `intent: "hint_override"`, `planner_rationale: "caller_hint"`. Unknown capability names return HTTP 400.

---

### Meta endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service status and list of registered capabilities |
| `GET` | `/capabilities` | All capabilities with names, descriptions, and actions |
| `GET` | `/intents` | Live planner intent config loaded from `config/intents.json` |
| `POST` | `/intents/reload` | Hot-reload `config/intents.json` from disk without restarting |

---

### History endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/history` | Last 100 requests, most recent first |
| `GET` | `/history/{request_id}` | Look up a specific request by ID (404 if not found) |
| `GET` | `/history/session/{session_id}` | All requests for a given session |
| `DELETE` | `/history` | Clear all history |

---

## Example queries

```json
{ "query": "What is the weather in Austin?" }
{ "query": "Calculate 2 ^ 10 + 5" }
{ "query": "Convert 500 USD to JPY" }
{ "query": "What time is it in London?" }
{ "query": "Show notes about circuit breakers" }
{ "query": "Search docs for retry and timeout guidance" }
{ "query": "Give me weather plus deployment notes and docs", "session_id": "briefing-1" }
{ "query": "50 * 3", "capabilities_hint": ["calculator"] }
```

---

## How the planner works

Intent definitions live in `config/intents.json`. Each intent has a description, example phrases, and a list of capabilities to invoke.

At runtime, the planner:

1. Tokenizes the query and strips common English stop-words
2. Computes cosine similarity between the query tokens and each intent's description + examples
3. Blends the top 3 intents that score ≥ 0.12 (multi-capability requests)
4. Falls back to direct capability metadata matching when no intent scores ≥ 0.08

The `intent_scores` map in every response shows the score assigned to each intent, making routing decisions transparent and debuggable.

---

## Controlled execution

- The planner outputs a bounded capability list per request
- `RequestService` executes only those capabilities — no arbitrary code paths are reachable
- Each capability runs in an isolated `try/except`; a single failure appends to `errors` and sets `status: "partial"` without aborting other capabilities

---

## Extending the service

To add a new capability:

1. Create `app/capabilities/<name>.py` implementing `Capability` with `execute(query) -> dict` and a `CapabilityMeta`
2. Register it in `app/registry.py`
3. Add a matching intent in `config/intents.json`
4. Call `POST /intents/reload` — no restart needed

To update intent routing without a code change, edit `config/intents.json` and call `POST /intents/reload`.

---

## Limitations

- Capability backends are mocked; real MCP server connections would replace the `execute` implementations
- The cosine similarity planner is lightweight; embedding-based or LLM routing would be more accurate at scale
- Request history is in-memory and resets on restart; a persistent store (Redis, database) is recommended for production
- No authentication or rate limiting is implemented in this POC
