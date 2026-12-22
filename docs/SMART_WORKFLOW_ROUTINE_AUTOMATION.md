# Smart Workflow & Routine Automation

SHIVAM can save named routines containing 1–10 ordered prompts for one managed agent. A routine can be run manually or scheduled daily, weekly, or at a minimum 30-second interval. Five-field cron expressions are also accepted by the API.

## Capabilities
- Create, list, update, pause, resume, and delete persistent routines.
- Execute the steps sequentially through the selected managed agent.
- Persist per-run status, timestamps, step results, and errors.
- Prevent concurrent duplicate runs of the same routine.
- Run due routines from the existing background scheduler and persist schedule checkpoints.
- Store routine configuration and history in a permission-restricted local JSON file using atomic replacement.
- Mirror the runtime module in the Android embedded Python package.

## Schedule formats
- Manual: no automatic execution.
- Daily: local time as `HH:MM`, e.g. `09:00`.
- Weekly: ISO weekday plus local time as `1@09:00` (1=Monday, 7=Sunday).
- Interval: seconds, minimum 30.
- Cron API: five fields (minute hour day month weekday).

The scheduler checks every 30 seconds. Exact wall-clock schedules are therefore best-effort and may start up to one polling interval late. Android/OEM background limits may delay or stop the process; real-device validation is still required.

## Safety boundary
Routine steps are prompts to SHIVAM's Gemini-backed managed agent. This feature does not grant arbitrary tool execution and does not automatically send messages, publish content, delete files, purchase items, or change device/account settings. Existing tool permissions and explicit approval requirements remain in force. Each step is a model task, not a guaranteed external side effect.

## API
- `GET /v1/workflows`
- `POST /v1/workflows` with `name`, `agent_id`, `steps`, `schedule_type`, `schedule_value`
- `PATCH /v1/workflows/{id}`
- `DELETE /v1/workflows/{id}`
- `POST /v1/workflows/{id}/run`
- `POST /v1/workflows/{id}/pause`
- `POST /v1/workflows/{id}/resume`
- `GET /v1/workflows/{id}/history`

No APK is built by CI and no pull request is merged automatically.
