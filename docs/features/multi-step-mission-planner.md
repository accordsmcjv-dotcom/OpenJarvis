# Multi-Step Mission Planner

The Mission Planner is an independent SHIVAM capability. It owns its SQLite
database (`mission_planner.db`) and exposes a dedicated API under
`/v1/mission-planner`. It does not read or write Life Context Engine,
Decision Memory, Predictive Intelligence, or other feature stores.

## Capabilities

- Create missions with an objective and 1–50 ordered steps.
- Track each step as pending, in progress, completed, failed, or skipped.
- Enforce sequential execution: a step cannot start until all earlier steps
  are completed or skipped.
- Retry failed steps, record results, and retrieve the next actionable step.
- Pause or resume a mission and track aggregate progress. Paused missions reject step updates; terminal missions cannot be reopened.

## API

- `GET /v1/mission-planner/missions`
- `POST /v1/mission-planner/missions`
- `GET /v1/mission-planner/missions/{mission_id}`
- `GET /v1/mission-planner/missions/{mission_id}/next-step`
- `PATCH /v1/mission-planner/missions/{mission_id}/steps/{step_id}`
- `PATCH /v1/mission-planner/missions/{mission_id}/status`
- `DELETE /v1/mission-planner/missions/{mission_id}`

No external action is executed by this planner; it only plans and records
progress. Execution integrations require a separate explicit feature.
