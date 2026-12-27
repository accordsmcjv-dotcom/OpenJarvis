# Self Health Monitor

Self Health Monitor is an independent SHIVAM capability. It collects a
snapshot only when the API is called; it does not run a background polling
loop. Its history is stored in its own SQLite database
(`self_health_monitor.sqlite3`), separate from every other feature store.

## Collected signals

- Host CPU utilization and logical core count.
- Host memory total, available, and utilization.
- Disk total, free space, and utilization for the server user's home volume.
- Current server process resident memory and uptime.
- Optional inference-engine health probe, when the engine exposes a
  synchronous `health()` method.
- Warning and critical indicators using fixed, documented thresholds.

Overall status is `healthy`, `degraded`, or `unhealthy`. An absent or
unprobeable engine is never reported as healthy. Metrics describe the machine
running the API server, not a separate Android client device.

## API

- `POST /v1/self-health/check` — collect and persist one snapshot.
- `GET /v1/self-health/current` — return the latest saved snapshot.
- `GET /v1/self-health/checks?limit=50` — list recent snapshots.
- `GET /v1/self-health/checks/{check_id}` — retrieve one snapshot.
- `DELETE /v1/self-health/history` — clear only this feature's history.

Set `OPENJARVIS_SELF_HEALTH_DB` to override the default database path.
No external telemetry service, background collection, device identifiers,
or unrelated feature databases are used.
