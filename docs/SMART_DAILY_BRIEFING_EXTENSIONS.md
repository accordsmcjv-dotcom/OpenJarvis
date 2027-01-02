# Smart Daily Briefing Extensions

This change extends the existing Marathi Daily Briefing without replacing its task/reminder summary.

## Included extensions

- **Upcoming Google Calendar events** — read-only, fetched from the connected Google Calendar connector. Returns at most eight future events. If Google Calendar is not connected, the panel says so and keeps the rest of the briefing available.
- **Current weather** — uses the existing secured `get_weather` tool path and the configured OpenWeatherMap credential. The default briefing location is Badnera, Maharashtra, India. Weather failures or missing credentials are shown as unavailable; no API key is exposed to the browser.
- **Priority work** — highlights open tasks explicitly marked urgent/high/critical, overdue tasks with a due date, and active reminders due within the next 24 hours. It displays at most five items, sorted by due time.

## API

- `GET /v1/connectors/briefing/calendar?limit=8`
- `GET /v1/connectors/briefing/weather?location=Badnera%2C%20Maharashtra%2C%20India`

Calendar access is read-only and requires an existing Google Calendar connection. Weather uses the server's secured tool execution path and requires a configured Weather credential and the `network:fetch` capability. The extension never changes calendar events. The server-side digest scheduler generates the daily digest at 09:00 Asia/Kolkata by default and persists its text/audio artifact. It does not send an Android push notification or force background audio playback; the app reads the generated artifact when opened. The schedule can be changed or disabled through the digest schedule API.

## Verification

- Frontend lockfile security remediation: `npm audit fix` updated Vite to 8.4.4 and semver to 6.3.2; `npm audit --audit-level=moderate`, frontend unit tests, TypeScript, and production build passed in GitHub Actions.
- Python/Rust advisory checks retain a narrow, exact-version exception for optional transitive packages where upstream has no safe replacement or the advisory is informational/maintenance-only. These are time-limited and re-reviewed through 2027-03-20; this is a tracked risk exception, not a claim that the upstream packages are patched.

- A focused GitHub Actions workflow runs the frontend tests and production build for this extension PR.

- Frontend unit tests cover priority selection, completed-task exclusion, reminder time windows, ordering, and result limits.
- Frontend production build and Python server tests run in GitHub Actions for this PR.
- Live Google OAuth and OpenWeatherMap calls require the user's own connected credentials and are not claimed as tested by mocked/CI checks.
## Scheduled morning digest
The server-side digest scheduler stores a Marathi daily digest at 09:00 Asia/Kolkata by default and records each execution in scheduler history. This is server-side generation only: it does not guarantee an Android push notification or automatic audio playback while SHIVAM is closed. Confirm a successful scheduler execution record on the deployed server before treating the live schedule as verified.
- Regression coverage asserts the default digest is enabled at `0 9 * * *` in `Asia/Kolkata`.
