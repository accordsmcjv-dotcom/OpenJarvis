# Automatic Work Organizer

The Automatic Work Organizer provides a persistent task inbox and a deterministic
daily planner through the API.

## Capabilities

- Create, list, inspect, update, and delete work items.
- Track status (todo, in_progress, done, cancelled), priority
  (urgent, high, medium, low), due date, estimate, project, and tags.
- Filter tasks by status or project and hide completed work.
- Generate a daily plan inside a configurable working window. The planner
  ranks eligible tasks by priority, then deadline, then creation time; it
  respects estimated duration and inserts the configured break between tasks.
- Persist tasks in SQLite across server restarts.

## API

All routes are under /v1/work-organizer.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /tasks | Create a task |
| GET | /tasks | List/filter tasks |
| GET | /tasks/{id} | Read a task |
| PATCH | /tasks/{id} | Update task fields |
| DELETE | /tasks/{id} | Delete a task |
| POST | /plan | Build and persist a daily schedule |

Create a task:

```json
{
  "title": "Prepare project proposal",
  "description": "Draft scope and milestones",
  "priority": "high",
  "due_at": "2026-12-16T17:00:00+05:30",
  "estimate_minutes": 60,
  "project": "Client onboarding",
  "tags": ["writing", "client"]
}
```

Generate a plan:

```json
{
  "day": "2026-12-15",
  "start_hour": 9,
  "end_hour": 17,
  "break_minutes": 15
}
```

The database defaults to ~/.openjarvis/work-organizer.db. Set
OPENJARVIS_WORK_ORGANIZER_DB to override the location.

The planner only schedules tasks that do not already have a scheduled_start.
It does not run task actions, infer user availability, or modify external
calendars; review the generated plan before relying on it.
