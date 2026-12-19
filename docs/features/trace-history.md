# Trace History

Trace History is an independently mounted read-only feature for searching and reviewing saved interaction traces.

## Independent feature boundary

- Dedicated frontend panel: `frontend/src/pages/TraceHistoryPanel.tsx`.
- Dedicated frontend API client: `frontend/src/lib/trace-history-api.ts`.
- Dedicated FastAPI router: `src/openjarvis/server/trace_history_routes.py`.
- Dedicated route tests: `tests/server/test_trace_history_routes.py`.
- The panel is mounted from the Intelligence & Memory page without keeping Trace History state or rendering logic in that page.

## Data ownership

Trace History reads the canonical interaction records from the core `TraceStore` (`traces.db`). It is intentionally read-only and does not create a second copy of conversation content in another database. The trace recorder remains the single source of truth; duplicating sensitive trace payloads would introduce synchronization and retention risks. This is a deliberate storage boundary, not a dependency on Learning Log or Digital Twin.

## API

`GET /v1/traces/history`

Query parameters:
- `limit`: 1–200, default 50.
- `query`: optional full-text query, maximum 500 characters.
- `agent`: optional agent filter.
- `outcome`: optional outcome filter when listing without a text query.

Response:
- `items`: trace ID, query, result, agent, model, outcome, and creation time.
- `count`: number of returned items.
- `total`: total number of records in the canonical trace store.

If the trace recorder is not configured, the endpoint returns an empty result. Internal store errors are converted to a generic HTTP 500 response.

## Verification

The dedicated route tests cover listing, agent/outcome filtering, text search, limit validation, missing recorder behavior, and safe error responses. Frontend CI validates the standalone panel and API client.
