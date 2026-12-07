# SHIVAM New App — Feature Parity Checklist

**Status key:** `AUDITED` = source inventory located; `NEW` = freshly implemented; `TESTED` = verified on target device. None of the legacy features are yet certified `TESTED` in the new app.

## 1. Existing app screens/components located
The previous frontend inventory identifies these screen-level modules:
- [ ] AgentsPage — agent management
- [ ] AppDrawerPage — app/module drawer
- [ ] ChatPage — chat and assistant
- [ ] DashboardPage — dashboard widgets
- [ ] DataSourcesPage — data-source integrations
- [ ] GetStartedPage — onboarding
- [ ] GovernmentSchemesPage — government schemes
- [ ] LogsPage — logs and diagnostics
- [ ] NotesPage — notes
- [ ] PhotoEditorPage — photo editing
- [ ] SettingsPage — settings
- [ ] SiteManagementPage — site management
- [ ] SiteRemindersPage — site reminders
- [ ] SmartCalculatorPage — calculator
- [ ] SmartConverterPage — converter

## 2. Existing frontend component inventory
- [ ] Chat: AudioPlayer, ChatArea, InputArea, MessageBubble, MicButton, ResearchTimeline, ShivamReactor3D, SystemPanel, ToolCallCard, XRayFooter, SpeakMessageButton
- [ ] Dashboard: CostComparison, EnergyDashboard, SmartBusinessAssistant, SmartFileManager, SmartPersonalTools, SmartTravelPlanner, SmartWorkflowAutomation, TraceDebugger
- [ ] Desktop/admin: AdminPanel, AgentsPanel, EnergyDashboard, LearningCurve, MemoryBrowser, SavingsDashboard, SettingsPanel, TraceDebugger, UpdateChecker
- [ ] Hooks/services: speech/TTS, API auth, memory, connectors, store/SSE, calls, scheduling, TTS

## 3. Feature parity requirements
- [ ] Reactor HUD is the new app's home; Dashboard remains separate
- [ ] Reactor states: idle/listening/thinking/speaking/executing
- [ ] Glass telemetry panel; preserve its internal layout
- [ ] Device telemetry: battery, time, network/Wi-Fi, RAM/storage/thermal, ringer/DND, headphones, notifications, screen/lock (only supported APIs/permissions)
- [ ] Weather: Badnera default, Shrirampur selectable
- [ ] Marathi Gemini chat, streaming, conversation history, attachments
- [ ] Voice input, playback, interruption, queue and offline fallback
- [ ] ElevenLabs Swapnil J voice integration (voice ID: sY45IbgHsqwL3lqU9fLk; API key must be entered privately, never committed)
- [ ] Fresh offline SHIVAM Wake Word detector, fresh model/runtime, silent idle, Android 14+ microphone FGS lifecycle
- [ ] Wake -> command capture -> response -> silent resume; diagnostic states and error reporting
- [x] Daily Briefing: local read-only summary of due tasks, reminders and calendar events for next 24 hours; action shortcuts included.\n- [x] Missions & Goals: private SQLite goals, measurable target/progress, auto-complete at target, pause/resume/delete and validation tests.\n- [x] Time Optimizer: priority/due-date driven local focus plan, work/rest rhythm and task navigation.\n- [x] Decision Memory: private offline SQLite journal for decision context, considered options, selected option, rationale, review date, searchable history and outcome updates; Robolectric validation added.\n- [x] Attention Filter: local preferences independently suppress SHIVAM reminder and Agent completion notifications; source notification history remains stored; does not filter notifications from other Android apps; Robolectric tests added.\n- [ ] Memory, smart recall, tasks, time optimizer, daily briefing
- [x] Offline notes: create, edit, delete and search storage layer; create/edit/delete screens are now connected
- [x] Offline reminders: create, status, delete, upcoming list and inexact notification scheduling are now connected
- [x] Digital Twin local parity layer: profile CRUD, explicit-consent Self Learning, enable/disable with clear, allowed categories, sensitive-data rejection, 200-entry cap, category counts
- [x] Smart Recall local search: notes + Digital Twin profile + consented learning, relevance ordering and per-source limits
- [x] Digital Twin / Smart Recall JVM automated tests: 10 tests passed (5 ranking + 5 Robolectric database integration tests)
- [ ] Digital Twin / Smart Recall real-device end-to-end verification
- [x] Work Organizer: offline SQLite task CRUD, category, manual priority, due date, next step, pending/completed/all filters, overdue/due-soon labels, priority/date sorting, and v1-to-v2 additive migration; 4 Robolectric test methods pass and Java compilation passes in latest GitHub validation.
- [ ] Work Organizer real-device end-to-end verification (pending APK permission and phone test).
- [x] Deep Research: dedicated screen, explicit per-search consent, encrypted local Tavily key setting, HTTPS credential submission, query validation, summary/source cards and HTTPS-only source opening; Java compilation and all 5 JVM validation tests pass in GitHub Actions.
- [ ] Deep Research live Tavily integration (requires user-provided key and configured HTTPS server).
- [ ] Deep Research real-device screen and source-link verification.
- [~] Agent Manager: on-device agent profile CRUD, enable/pause, private chat, task CRUD/status, Gemini task runs, persistent run history, WorkManager one-shot/repeating schedules (minimum 15 minutes), explicit-consent Learning Log (sensitive-data filter and 200-entry cap), per-agent Trace History, per-agent in-app/Android notification channels, and global allowlisted read-only local tools (clock, notes search, pending tasks). Source compilation and JVM tests pass in latest Actions run `47606980748` (9 AgentStore Robolectric test methods included). External SendBlue/channel delivery, external tool providers/credentials, WebSocket live events, remote managed-agent endpoints and full legacy orchestration remain incomplete.
- [x] Calendar / Events: private offline SQLite event records, date-range listing, create/edit/delete UI, validation and Robolectric tests added; latest-source CI verification pending. Device calendar sync/permissions not yet implemented.\n- [~] Secure provider settings: Gemini, ElevenLabs, Tavily, SHIVAM HTTPS server and optional session token fields are wired to encrypted CredentialStore; secrets are not committed. Full data-source connector catalog, auth refresh/validation and provider-specific connection tests remain incomplete.
- [x] Quick Capture: home/module shortcut, immediate private NotesStore save and recent capture list; included in next source validation.\n- [x] Site Management: offline site/website visit CRUD, planned/visited/cancelled filters, optional URL handoff, private notes, planned date/time and optional Android reminder; SiteVisitStore Robolectric tests exist. Source and tests are integrated; physical-device UI/reminder delivery verification remains pending.
- [x] Government Schemes: searchable offline catalog, Marathi summaries/categories, strict official HTTPS-domain allowlist, explicit browser handoff; catalog validation tests exist. Current catalog is informational, not a live eligibility/benefit API.
- [x] Smart Calculator and Smart Converter: offline calculation/conversion screens and validation/unit tests; advanced graphing/financial calculator parity remains to be audited.
- [ ] Photo editor (preserve original face/identity on edits)
- [~] File Manager: source screen is wired; full filesystem browsing, document operations, summaries and backup/restore are not yet parity-complete.
- [ ] Smart business, travel, personal tools and workflow automation
- [ ] Cost/energy dashboards, trace debugger, learning curve and savings analytics
- [x] Live Device Telemetry screen: battery level/charging/temperature, RAM, internal storage, validated internet, network type, device model/Android version, current time, interactive-screen and keyguard-lock state, ringer mode, wired/Bluetooth headset state, DND-access state; manual refresh; local-only readout. Notification contents are not read because Notification Listener access is not implemented. Source added; telemetry Java compilation and JVM tests passed in source-validation runs `47770755038` and `47770883876`; physical-device verification pending.
- [x] Reactor Home live status panel: local time, battery percentage and validated internet status with manual refresh; wake-word training state shown honestly. Source added in commit `715486e`; Java compilation passed in run `47804907295`; JVM tests are currently running; physical-device verification pending.
- [x] Logs and Self Diagnostics: privacy-limited local event history, clear-log confirmation, device/app version, RAM/storage/battery/network report and refresh; UI source present. Crash reporting/export, update checker and broader security controls remain incomplete; physical-device verification pending.
- [~] Phone actions/app launching: app-launcher source screen exists; full permission-safe action coverage and device verification remain.
- [ ] Offline-status and limited-offline capabilities

## 4. Backend/API audit still required
- [ ] Enumerate every API route and callable tool in the legacy backend
- [ ] Map each route to a fresh Android implementation or a documented remote API
- [ ] Preserve authentication and provider behavior without copying credentials
- [ ] Define offline behavior and error states for every network-dependent feature

## 5. New-app verification gates
- [x] Independent `NEW_APP/` workspace and branch created
- [x] Minimal Android project builds in GitHub Actions
- [ ] Full app UI and real navigation implemented (navigation shell and notes/reminders flows now exist)
- [ ] All feature modules implemented (most modules still require fresh implementations; informational screens are placeholders)
- [~] Fresh Wake Word architecture scaffold only: independent model-agnostic streaming coordinator, calibrated-threshold contract, audio-source boundary, diagnostics and Android microphone-FGS permission declarations. No legacy Sherpa/model/service code is copied. A trained SHIVAM keyword model adapter and end-to-end capture loop are NOT implemented yet; service intentionally reports MODEL_REQUIRED and exits rather than falsely claiming to listen. Screen-off/device validation remains pending.
- [~] Java source compilation passed on recent runs. A Privacy Scan preview-masking regression was identified and fixed in commit 107a92a; latest-source Java compilation passed in run `47804907295`; JVM tests are still running. No APK was assembled.
- [ ] Static analysis/lint checks pass
- [ ] Install/startup/crash test on POCO C55 / Android 14
- [ ] Wake Word real-device test: screen-off, idle silence, capture, answer, resume
- [ ] Verify every screen, API, permission and failure path
- [ ] Final APK artifact verified by content, size and install test

**Important:** The current 12 KB APK is only a build-proof shell and is not a usable SHIVAM release. A checklist item is not complete merely because it is listed or a placeholder screen exists.

## Work Organizer verification status (2026-12-06)
- Legacy read-only endpoint behavior audited from the old backend.
- New task schema upgraded additively from database version 1 to 2; existing rows retain their title/details/completion state and receive safe defaults for new fields.
- UI now supports task title/details, category, priority, optional due date, next step, complete/reopen/delete, and pending/completed/all filters.
- Lists are ordered by priority then due date; overdue and due-within-24-hours labels are informational only.
- Robolectric tests added for CRUD, completion/reopen, sorting, filters, validation, and v1 database migration.
- Latest-source GitHub Actions run `47603051077` completed successfully: `compileDebugJavaWithJavac` and `testDebugUnitTest` both passed. The four test methods cover CRUD/status transitions, priority/date sorting and filters, validation, and v1-to-v2 migration.
- No APK was built. Real-device testing remains pending and is tracked separately.


## Deep Research verification status (2026-12-06)
- Latest-source GitHub Actions run `47604348661` completed successfully: `compileDebugJavaWithJavac` and `testDebugUnitTest` both passed; all five Deep Research validation tests are included.
- This validation compiles Java sources and runs JVM tests only. It does not assemble an APK.
- Live Tavily integration and real-device verification remain pending because they require the user's configured HTTPS server, private Tavily credential, and permission to test/install an APK.


## Agent Manager verification note (2026-12-06)
- Source implementation added in `AgentStore`, `GeminiClient.sendAgent`, and `MainActivity` Agent screens.
- Latest Android-source validation run `47605512643` passed both `compileDebugJavaWithJavac` and `testDebugUnitTest`.
- Agent execution is text-only Gemini conversation. It does not run phone actions, arbitrary tools, channel integrations, background schedules, or autonomous learning.
- API key remains in encrypted local `CredentialStore`; profile and chat history are stored in app-private SQLite.


## Agent task and run history scope
- Tasks are user-created and stored locally; statuses are pending/active/completed/failed.
- A manual Run invokes Gemini text generation with the Agent's instructions; output/error and timestamps are stored locally.
- No autonomous scheduler, external tools, phone actions, channel delivery, or unattended execution is enabled.
- Database schema v2 adds task/run tables with an additive migration from the prior v1 Agent database.

- [ ] Agent Manager real-device verification (requires user-authorized APK build and phone test).


## Agent Manager expanded implementation (2026-12-06)
- Agent database schema v3 adds schedule, learning, trace, channel and tool-allowlist tables. Migrations are additive from v1/v2 and preserve existing agent profiles, conversations, tasks and run history.
- Scheduling uses AndroidX WorkManager persistent one-time jobs; repeating intervals are re-enqueued after each run. Agent pause cancels pending work and resume re-enqueues it. Jobs require an enabled Agent and stored Gemini key, save output/error into Run History, and write trace events. This is background Gemini text execution only; it does not perform phone actions.
- Learning Log only stores after explicit user consent, rejects common secret/identity-number patterns, and retains the newest 200 entries per Agent. Completed Run output can be manually saved after a confirmation prompt.
- Trace History records manual and scheduled run start/completion/failure events.
- Channels include always-retained in-app Run History and opt-in Android result notifications. External SendBlue delivery is not enabled because the old repository's frontend API calls were found without matching verified backend route handlers.
- Secure Tools are a fixed allowlist of read-only local functions: local clock, note search and pending task listing. They execute only when the user manually runs an Agent task or an approved schedule; sensitive note/task text is filtered before being sent to Gemini. No arbitrary code, file writes, external API calls or phone controls are exposed.
- [ ] External SendBlue channel verification/webhook/send/health integration (requires verified server API contract and credentials).
- [ ] External tool discovery, encrypted provider credentials and remote tool execution (requires verified server-side contract and per-tool permission model).
- [ ] Legacy WebSocket progress events, remote managed-agent checkpoints/recovery, budgets and full autonomous orchestrator parity.
- [ ] Real-device verification of WorkManager execution across app close/reboot, Android notification permission and Gemini background response.


## Finance — source implementation (2026-12-06)
- Added private offline SQLite ledger for income and expenses.
- Supports create, edit, delete, category, amount, optional note, ISO date validation, all/income/expense filters, total income/expense/balance and 2-decimal display.
- Input validation rejects unsupported types, non-finite/non-positive/oversized amounts, empty/oversized categories, oversized notes and invalid calendar dates.
- Added four Robolectric test methods covering totals, CRUD/filter/order, invalid inputs and result limits.
- Latest-source compile and JVM validation is pending. Real-device verification remains pending. No APK was built.
\n\n## Calendar / Events (2026-12-06)\n- New independent local event store and UI added: title, details, location, start/end date-time, upcoming range listing, edit/delete.\n- Two Robolectric test methods cover CRUD, range filtering, limit and validation.\n- CI source compile/unit test is pending; no APK assembled and no phone test performed.\n\n## Quick Capture (2026-12-06)\n- Added rapid text capture from the home screen and module list; records are stored in the app-private Notes database and shown in a recent-capture feed.\n- CI verification pending; no APK/device test.\n\n## Missions, Goals and Daily Briefing (2026-12-06)\n- Goals store/UI and 2 Robolectric test methods added; CI pending.\n- Daily Briefing aggregates local tasks/reminders/events only; no cloud data is required.\n- No APK generated; phone verification is pending.\n\n## Time Optimizer (2026-12-06)\n- Added a local planning screen using task priority and due dates; no external service or new permission.\n- Source validation pending; no APK/device test.\n\n## Night Review (2026-12-06)\n- Added local completed/pending task recap and a private dated reflection saved into Notes. CI validation pending.\n\n## Priority Manager (2026-12-06)\n- Added local urgent/overdue task triage with direct task editing; CI validation pending.\n\n## Business Follow-ups (2026-12-06)\n- Added private SQLite tracker with open/waiting/done statuses, dated next action and local UI. Two Robolectric test methods included.\n- Source CI pending; no APK/device test.\n\n\n## Decision Memory (2026-12-06)\n- Added private offline SQLite decision journal with title, context, considered options, selected option, rationale, optional review date and later outcome.\n- Added searchable screen, create form, outcome editing and delete action.\n- Added Robolectric tests for save/search/outcome/delete, required-field validation and result limits.\n- GitHub source validation is triggered by the latest commits; no APK assembled and no device test.\n

## Swapnil J Marathi voice (2026-12-06)
- Verified exact ElevenLabs workspace voice `Swapnil J - Marathi Podcast Host`, male, Marathi (`mr`), voice ID `sY45IbgHsqwL3lqU9fLk`.
- Added Android HTTPS TTS client using `eleven_multilingual_v2`, API key header (not URL/logs), bounded text length, temporary cache audio cleanup and MediaPlayer lifecycle handling.
- Added voice test screen, playback stop control, and connected Gemini chat plus Agent replies to Swapnil J speech.
- API-key validity, paid quota, actual audio playback and device behavior remain unverified until the user supplies a key and tests on device.
- No Android system female TTS fallback is used. No APK assembled.
\n\n## Attention Filter (2026-12-06)\n- Added local per-category mute preferences for reminder and Agent completion notifications.\n- Integrated filtering at notification delivery; records/tasks/runs remain stored and accessible.\n- UI states scope clearly: this does not control notifications from other Android apps.\n- Robolectric tests cover default delivery, independent category settings, reset and invalid category handling.\n- CI verification pending; no APK/device test.\n

## Privacy Scan (2026-12-06)
- Added on-device pattern checks for email addresses, Indian mobile numbers, Aadhaar-like 12-digit values, PAN-like values and common API/secret token formats in the app's local Notes and Tasks only.
- The scan is read-only, does not persist matched values, does not send data to a server, and masks matched strings in the displayed preview.
- Result set is capped at 100 findings; this is a heuristic scan and can produce false positives or miss formats it does not recognize.
- Added four JVM unit tests for detection, masking, local-source scope and empty input.
- Source compilation/unit test validation is running; no APK built and no phone test performed.


## File Manager implementation (2026-12-06)
- [x] Added a private file-reference index using app-private preferences; it stores selected SAF content URIs, not copies of the user's files.
- [x] Added Android system document picker integration, persisted read permission, file name/MIME/size metadata, open action, and remove-from-index action.
- [x] Removing an entry releases SHIVAM's URI permission but does not delete the original file.
- [x] Added four Robolectric tests for add/list, duplicate prevention, isolated removal, blank-input validation and clear.
- [~] Password-encrypted local SQLite backup/restore is now implemented in source; CI and real-device validation are pending. API keys and preferences are intentionally excluded.
- [ ] Real-device SAF permission persistence and file-opening verification pending.


## Legacy source audit reference
- [x] Initial read-only map of legacy HTTP routes and Android callable tools recorded in `NEW_APP/LEGACY_PARITY_AUDIT.md`.
- [ ] Full handler schemas, frontend behaviors, approval gates and parity mapping remain under audit; source discovery is not implementation completion.


## Encrypted Backup / Restore implementation (2026-12-06)
- [x] Password-based AES-256-GCM encryption with PBKDF2-HMAC-SHA256 key derivation; password is never stored.
- [x] Backup covers SHIVAM private SQLite databases after closing store handles so SQLite can checkpoint data.
- [x] Restore validates archive names, size limits, database integrity and authentication before replacing data; staged restore keeps rollback copies.
- [x] Restore is user-confirmed and imports through Android's system document picker.
- [x] API keys, encrypted credential preferences and file-reference preferences are intentionally not included in the backup.
- [x] Three Robolectric tests added for successful restore, wrong-password rejection and short-password validation.
- [ ] GitHub compile/unit-test verification pending; external Maven Central rate limiting affected an earlier run.
- [ ] Real-device backup, restore, wrong-password and interrupted-restore verification pending.

## Follow-up verification work (2026-12-06)
- [x] Gemini chat input validation: API key and prompt length checks; tests passed in GitHub Actions.
- [x] Gemini model updated from 2.5 Flash to 3.8 Flash. Java compilation and JVM tests passed in run `47631330086`; request format remains the supported `generateContent` REST shape.
- [x] ElevenLabs Swapnil J: fixed voice ID/name are asserted; API key validation and speech text length tests passed in run `47630171607`. Live synthesis and playback still require a private key and device test.
- [x] Tavily Deep Research: query/key validation tests and null-callback guard; Java compilation/JVM tests passed in run `47631259924`. Live research still requires a private key and configured HTTPS backend.
- [x] SHIVAM API client: HTTPS-only host validation, no embedded credentials/query/fragment, restricted `/v1/` paths, and redirects disabled. Validation suite passed in run `47631259924`.
- [x] Reminder scheduling: Robolectric tests for alarm scheduling, notification channel creation, invalid reminder rejection and safe cancellation passed in run `47631123380`.
- [x] Android 13+ reminder flow now requests notification permission when a reminder is created. Source compilation passed; one unit-test run was blocked by Maven Central HTTP 429 while downloading a Robolectric dependency, not by a reported test assertion.
- [x] Backup/Restore: added tampered-authentication-tag rejection and data-preservation test; passed in run `47629963214`. Backup creation now also enforces the same 64 MiB total-size ceiling used by restore.
- [x] Privacy Scan: verifies that every sensitive value in a record is masked in each preview; tests passed in run `47629972350`.
- [ ] Live Gemini/Tavily/ElevenLabs provider calls and real-device notification/audio verification remain pending private API keys, configured backend and explicit device testing.
- [x] Latest source validation after the total-backup-size guard passed in GitHub Actions run `47631446840` (Java compilation and JVM tests). No APK was assembled.


## Site Management / Site Visits — first data-layer step (2026-12-06)
- [x] Added a new private offline SQLite store for planned site visits, site name, optional HTTP/HTTPS URL, purpose, notes, planned time, visited time and status.
- [x] Added strict URL validation (rejects javascript/data schemes, missing hosts and embedded user credentials), bounded text fields and bounded listing.
- [x] Added Robolectric tests for create/update/status/delete, unsafe URL rejection and result limits.
- [x] Added the Site Management screen to the feature list with planned/visited/cancelled/all filters, create/edit/delete, status changes and safe optional website opening.
- [x] Added optional Android visit-time reminders linked to the site visit record; completing, cancelling, editing or deleting a visit cancels the previous linked alarm and reminder record.
- [x] Added Android 13+ notification permission request for site-visit alerts.
- [x] Final MainActivity + database migration + site-visit reminder integration compiled and all JVM tests passed in GitHub Actions run `47632571095`. No APK assembled and no phone test performed.

## Self Health / Local Diagnostics (2026-12-06)
- [x] Added an on-device read-only diagnostics panel for device/Android/app version, RAM, internal storage and battery state.
- [x] Shows only whether Gemini, ElevenLabs, Tavily and server URL settings are present; it never displays key contents.
- [x] Shows local-store initialization and clearly marks wake-word model availability and real-device testing as pending.
- [x] Added refresh and navigation controls; corrected labels to avoid claiming HTTPS validation or a trace viewer where those checks/views are not yet implemented.
- [x] Java compilation and JVM unit tests passed in GitHub Actions run `47632770941`.
- [ ] Dedicated diagnostics UI tests and physical-device verification remain pending. No APK assembled.

## Smart Calculator — initial offline implementation (2026-12-06)
- [x] Added a bounded arithmetic parser supporting parentheses, unary signs, decimals and standard operator precedence; no scripting engine or code execution.
- [x] Connected the calculator feature tile to an interactive Marathi UI with calculate and clear actions.
- [x] Added JVM tests for precedence, parentheses, unary signs, decimal division, division by zero, malformed/trailing input and input length limits.
- [x] Smart Calculator UI and parser passed Java compilation and all JVM tests in GitHub Actions run `47669027863`.
- [ ] Real-device UI verification pending. No APK assembled.

## Smart Converter — initial offline implementation (2026-12-06)
- [x] Added conversions for length, mass, time and temperature, including Fahrenheit/Celsius/Kelvin.
- [x] Connected the feature tile to a Marathi conversion screen with numeric value and From/To unit fields.
- [x] Added tests for common conversions, equivalent units and invalid/mixed categories.
- [x] Java compilation and all JVM tests passed in GitHub Actions run `47669027863`; real-device UI verification pending. No APK assembled.

## Government Schemes — official portal directory (2026-12-06)
- [x] Added an offline-searchable directory with categories and summaries for selected central scheme/service portals.
- [x] Includes myScheme discovery portal and official portals for agriculture, health, housing, education, banking, employment and related services.
- [x] Portal launch is user-initiated and restricted by an HTTPS domain allowlist; no personal eligibility data is collected or sent.
- [x] Added JVM tests for text/category search and allowed/blocked URL domains.
- [x] GitHub Java compilation and JVM tests passed in source-validation runs `47669884165`, `47669923349` and `47669956567`; real-device browser handoff pending. No APK assembled.
- [ ] This is a portal directory, not a live eligibility engine or application-status integration; official portals must be checked for current terms.

## Logs — private local app event history (2026-12-06)
- [x] Added a private on-device event log with a fixed 100-entry cap and newest-first view.
- [x] Only static feature-open labels are recorded; prompt contents, API keys, personal notes and file names are not passed to the logger.
- [x] Secret-like labels, control characters and oversized labels are rejected; users can clear the history.
- [x] Added JVM/Robolectric tests for ordering, size cap, sensitive-label rejection and clearing.
- [x] GitHub Java compilation and JVM tests passed in source-validation run `47669956567`; physical-device verification pending. No APK assembled.

## Phone Actions / User-selected App Launcher (2026-12-06)
- [x] Added Android launcher-intent visibility query, not broad `QUERY_ALL_PACKAGES` access.
- [x] Added an app list with local name/package search; apps open only after the user taps the selected row.
- [x] No automated interaction with other apps, no accessibility control, and no background app launching.
- [x] GitHub Java compilation and JVM tests passed in source-validation run `47669956567`; physical-device app visibility/launch verification pending. No APK assembled.


## Wake Word — status transparency UI (2026-12-06)
- [x] Connected the SHIVAM Wake Word feature tile to a dedicated status screen rather than a generic placeholder.
- [x] Clearly reports `MODEL_REQUIRED`; no claim of active listening, lock-screen operation or successful detection until a new keyword model and end-to-end tests are integrated.
- [x] Documented silent standby, no legacy code/model reuse, and real-device validation as requirements.
- [ ] New offline keyword model, audio capture/recognition loop, foreground-service permissions, locked-screen behavior and device tests remain unfinished. No APK assembled.

## Latest validation follow-up
- [x] Fixed the official-domain allowlist to accept the exact `www.pmuy.gov.in` and `www.ncs.gov.in` catalog hosts.
- [x] Rechecked latest cumulative source-validation runs: Java compilation and JVM tests passed (runs `47669884165`, `47669923349`, `47669956567`). The www-domain allowlist, event-log ordering/length regression and wake-word status UI all passed. These workflows do not assemble an APK.
- [ ] Real-device verification remains pending; this must not be reported as completed until actually tested on the phone.


## Email Drafts — local-first implementation (2026-12-06)
- [x] Added a private SQLite store for recipient, CC, subject and body; supports create, update, bounded listing and delete.
- [x] Added a Marathi screen to create/edit/delete drafts and hand them off to the user's chosen mail app through Android ACTION_SENDTO.
- [x] SHIVAM does not send email itself; sending remains an explicit action in the user's mail app. No Gmail access, mailbox reading or background sending is enabled.
- [x] Added Robolectric store tests for create/list/update/delete, missing or blank required fields, oversized recipient/CC/subject/body values, and the 200-item listing cap.
- [x] GitHub Java compilation and JVM tests passed in run `47671219565`. [ ] UI-level and real-device mail-app handoff verification remain pending. No APK assembled.


## Approval Manager — local explicit approval queue (2026-12-06)
- [x] Added a private SQLite queue for user-reviewed action requests with bounded title/details and pending/approved/rejected states.
- [x] Added a Marathi screen to create requests, review their details, approve/reject pending items, filter pending/all and delete records.
- [x] Approval is only a recorded decision; it does not execute the requested action or call external tools.
- [x] Added three Robolectric test methods covering request creation/listing, one-time decision transitions, invalid input/status, deletion and result limits.
- [x] Added Email Drafts and Approval Manager databases to the encrypted backup database set.
- [x] Java compilation and JVM tests passed in run `47671309086`. [ ] Physical-device UI verification pending. No APK assembled.


## Knowledge Graph — explicit local relationships (2026-12-06)
- [x] Added a private SQLite graph-link store for user-authored source, relationship, target and optional notes.
- [x] Added Marathi search/list/create/delete UI; no automatic relationship inference or cloud upload.
- [x] Included the knowledge graph database in encrypted backup.
- [x] Added two Robolectric test methods for link creation, search, delete, required fields, field limits and result caps.
- [x] Latest source validation passed Java compilation and JVM tests in run `47671473646`. [ ] Physical-device UI verification pending. No APK assembled.


## Risk Predictor — local read-only risk signals (2026-12-06)
- [x] Audited the legacy `/v1/risk-predictor` behavior: incomplete tasks, overdue reminders and site follow-ups; legacy response explicitly does not take automatic actions.
- [x] Added a new local analyzer for overdue / near-due tasks, overdue / next-72-hour pending reminders, and past planned site visits needing status review.
- [x] Added a dedicated Marathi screen, module navigation and refresh action. Results are capped at 50 and sorted by severity/time.
- [x] Signals are heuristic review prompts, not guaranteed predictions; no data leaves the device and no action runs automatically.
- [x] Java compilation and all JVM tests passed in run `47672190637`. [ ] Real-device UI verification pending. No APK assembled.


## Proactive Suggestions — local next-step prompts (2026-12-06)
- [x] Audited the legacy route: suggests a small next action for pending tasks and preparation for reminders; approval is required.
- [x] Added a local-only suggestion engine for incomplete tasks and pending reminders, bounded to 12 suggestions.
- [x] Added a Marathi module screen. Users can create a request in Approval Manager; this only records the request and does not execute it.
- [x] Added JVM tests for next-step text, completed/closed filtering and the 12-item cap.
- [x] Java compilation and JVM tests passed in run `47672403199`. [ ] Real-device UI verification pending. No APK assembled.


## Predictive Intelligence — local time-window signals (2026-12-06)
- [x] Recreated the legacy route's core behavior: list incomplete tasks and reminders whose due time is within the next 72 hours (including overdue reminders).
- [x] Added a dedicated Marathi module screen with local timestamp context and manual refresh.
- [x] Added JVM tests for pending/completed filtering, 72-hour boundary behavior and the 20-result cap.
- [x] Read-only and offline; no automatic actions or external data transmission.
- [x] Java compilation and JVM tests passed in run `47672558593`. [ ] Real-device UI verification pending. No APK assembled.


## Life Context — cross-feature local search (2026-12-06)
- [x] Recreated the legacy Life Context lookup across private notes, Digital Twin, enabled Self Learning, tasks, pending reminders, site visits and recent SHIVAM Agent messages.
- [x] Extended results to user-authored Knowledge Graph links.
- [x] Added a Marathi search screen with 2–100 character validation; all reads remain local and bounded by store result limits.
- [x] Added JVM tests for case-insensitive matching, Marathi text and invalid query boundaries.
- [x] Java compilation and JVM tests passed in run `47672742624`. [ ] Real-device UI verification pending. No APK assembled.
- [ ] Conversation coverage is limited to messages saved under SHIVAM Agents; this does not recreate legacy global chat-history indexing.


## Smart Actions — approval-gated local prompts (2026-12-06)
- [x] Recreated the legacy behavior: pending task next steps and reminder preparation prompts due within 24 hours.
- [x] Added a Marathi module screen with explicit Approval Manager handoff.
- [x] Every action prompt is marked approval-required; the app only records the request and never executes it automatically.
- [x] Added JVM tests for eligibility, closed-item filtering and the 20-item cap.
- [x] Smart Actions eligibility/limit tests passed in run `47672803268`; integrated screen Java compilation and all JVM tests passed in run `47672836158`. [ ] Real-device UI verification pending. No APK assembled.


## Smart Travel Planner — private offline trip plans (2026-12-06)
- [x] Added a private SQLite trip store for origin, destination, date, transport mode, notes and up to 30 checklist items.
- [x] Added a Marathi planning screen for car, bike, bus, train, flight and walking trips; saved plans can be opened in Google Maps using an explicit user tap or deleted.
- [x] Included travel plans in encrypted local backup.
- [x] Added Robolectric tests for create/list/delete, checklist persistence and validation.
- [x] Java compilation and JVM tests passed in runs `47673181579` and `47673228606`, including strict date validation. [ ] Real-device navigation handoff verification pending. No APK assembled.
- [ ] Live transit/train schedule and route estimates are not included in this local planner.


## Smart Workflow Automation — local template and step lifecycle (2026-12-06)
- [x] Added private SQLite workflow storage with title, template, step IDs, completion state and timestamps.
- [x] Added Site Visit, Client Follow-up and Daily Routine templates plus custom workflows.
- [x] Added a Marathi screen to create workflows, mark steps complete/incomplete and delete workflows.
- [x] Included workflow storage in encrypted local backup; added Robolectric lifecycle and validation tests.
- [x] Java compilation and JVM tests passed in run `47673338903`. [ ] Real-device UI verification pending. No APK assembled.
- [ ] Legacy workflow triggers, timed automation and external integrations are not enabled; this is a local checklist workflow only.


## Photo Editor — local non-generative editing (2026-12-06)
- [x] Added SAF image selection and a preview with brightness, contrast, saturation, 90-degree rotation and horizontal flip.
- [x] Added optional user-entered text overlay and export to a new JPEG through the Android document picker; original image is never overwritten.
- [x] No AI face retouch, face reconstruction or identity-changing operation is used. The editor only applies global pixel transforms and the user's own text.
- [x] Later cumulative Java compilation/JVM tests passed in run `47673911249` with the Photo Editor source included. [ ] Real-device image import/export verification pending. No APK assembled.
- [ ] Advanced crop tools, layers and selective edits are not included in this first safe offline version.


## Offline Status — network and local-feature visibility (2026-12-06)
- [x] Added Android validated-network status detection and a Marathi Offline Status screen.
- [x] Clearly separates local offline features from Gemini/Tavily/external services that need internet.
- [x] Added the narrow ACCESS_NETWORK_STATE permission and unit tests for status descriptions.
- [x] Java compilation and JVM tests passed in runs `47673756102` and `47673762489`, including the network-state permission. [ ] Device network-state verification pending. No APK assembled.
- [ ] Remote server/cloud health is intentionally not inferred from network connectivity.


## Document Studio — local text import and PDF/TXT/CSV export (2026-12-06)
- [x] Added a Marathi document editor with title, body and live word/character counts.
- [x] Supports TXT/CSV import through Android's document picker (100 KB limit).
- [x] Exports PDF, TXT and CSV to a new user-selected file; PDF output paginates long text.
- [x] Added document validation, word-count and safe-filename tests.
- [x] Java compilation and JVM tests passed in runs `47673825991`, `47673830022` and `47673911249`. [ ] Real-device import/export verification pending. No APK assembled.
- [ ] Legacy DOCX/XLSX generation and extraction, plus AI summarization, remain separate parity gaps.


## Memory Dashboard — privacy-safe local memory counts (2026-12-06)
- [x] Added aggregate counts for notes, tasks, pending reminders, Digital Twin, consented Self Learning, agents/messages, Knowledge Graph, workflows and pending approvals.
- [x] Added a Marathi screen with manual refresh; no memory text or sensitive record contents are displayed.
- [x] Added unit tests for aggregation and negative-count handling.
- [x] Java compilation and JVM tests passed in run `47674410659`. [ ] Real-device verification pending. No APK assembled.
- [ ] Counts are bounded by each store's list limit; global legacy chat-history and full database-size statistics are not included.


## Live Weather — Badnera default / Shrirampur option (2026-12-06)
- [x] Added live current-weather lookup through Open-Meteo geocoding and forecast APIs; no API key or location permission required.
- [x] Badnera, Maharashtra is the default city; Shrirampur, Maharashtra is selectable.
- [x] Shows temperature, feels-like temperature, humidity, precipitation, wind and Marathi weather description.
- [x] Network calls run off the UI thread; added weather-code translation tests.
- [x] Weather-code JVM tests passed in run `47674544550`; integrated UI Java compilation/JVM tests passed in run `47674616812`. [ ] Real-device network verification pending. No APK assembled.
- [ ] This is current conditions only; hourly/daily forecast, alerts and offline caching are not yet included.


## Train Live Data — official NTES handoff (2026-12-06)
- [x] Added a Marathi Train Live Data screen with Spot Your Train, Live Station, Train Schedule and Trains Between Stations entry points.
- [x] Added official NTES website and CRIS NTES Android app links plus a user-tap 139 dialer action.
- [x] No train status or platform data is fabricated or scraped; live details are shown by the official NTES service.
- [x] Java compilation and JVM tests passed in run `47674664196`. [ ] Direct in-app live-data API integration and device handoff verification remain pending. No APK assembled.


## Cost Comparison — local expense category analysis (2026-12-06)
- [x] Added category aggregation from locally saved Finance expenses, sorted highest spending first.
- [x] Added Marathi comparison screen with totals, record counts and manual refresh.
- [x] Excludes income and does not connect to bank accounts; added Robolectric aggregation test.
- [x] Category aggregation tests passed in run `47674697510`; integrated screen Java compilation/JVM tests passed in run `47674712167`. [ ] Device UI verification pending. No APK assembled.


## Expanded device telemetry (2026-12-06)
- [x] Self Health diagnostics now reports current time, network transport, ringer mode, wired/Bluetooth/USB headset presence, screen interactive state, keyguard lock state, Android thermal status (API 29+) and DND policy access.
- [x] All readings are local Android system APIs; no additional broad device permission or network upload was added.
- [x] Java compilation and JVM tests passed in runs `47674759654` and `47674983333`, including battery temperature, voltage and charging source. [ ] Physical-device verification pending. No APK assembled.


## Memory Conflict Scan — local potential-duplicate review (2026-12-06)
- [x] Compares same-title Notes, Digital Twin and consented Self Learning records for different text.
- [x] Shows bounded candidate pairs in Marathi; no record is edited, merged or deleted automatically.
- [x] Clearly labels matches as potential conflicts, not semantic proof; added JVM tests for normalization, limits and empty input.
- [x] Scanner tests passed in run `47674812402`; integrated screen Java compilation/JVM tests passed in run `47674827455`. [ ] Physical-device verification pending. No APK assembled.
- [ ] Does not yet compare global chat history, vector-index entries or external connectors.


## Cloud Status — local key status and opt-in Gemini check (2026-12-06)
- [x] Added a Marathi Cloud Status screen for validated internet and whether Gemini, Tavily and ElevenLabs keys are saved (never reveals key values).
- [x] Added an explicit user-tap Gemini API test using a minimal prompt; no background API request.
- [x] Java compilation and JVM tests passed in run `47674887512`. [ ] Real-device Gemini API verification pending. No APK assembled.
- [ ] This does not test Tavily/ElevenLabs endpoints or any separate cloud server until their dedicated checks are added.


## Marathi Push-to-Talk — system speech recognition handoff (2026-12-06)
- [x] Added an explicit microphone button in SHIVAM chat that requests one Marathi (mr-IN) speech-recognition result and places it in the message field.
- [x] Uses Android's installed recognition activity; no continuous recording or background microphone use.
- [x] Java compilation and JVM tests passed in run `47674949287`. [ ] Real-device speech recognition verification pending. No APK assembled.
- [ ] This is tap-to-speak only; it does not replace the new offline SHIVAM wake-word model or locked-screen listening.


## Calendar provider handoff (2026-12-06)
- [x] Added a user-selected handoff from a saved SHIVAM event to the phone's Calendar app using ACTION_INSERT.
- [x] Passes title, description, location and start/end times; the user confirms saving in the selected calendar app.
- [x] Cumulative Java compilation/JVM tests passed in run `47675167802` with this Calendar handoff included. [ ] Physical-device Calendar app verification pending. No APK assembled.
- [ ] This is one-way event handoff, not background Google Calendar OAuth sync.


## Communication Tools — explicit phone/SMS/share handoffs (2026-12-06)
- [x] Added Marathi screen to validate phone number and message text.
- [x] Opens the system Dialer, SMS composer or Android share chooser only after a user tap; no call or message is sent automatically.
- [x] Added JVM validation tests for phone formatting and message boundaries.
- [x] Phone/message validation tests passed in run `47675228674`; integrated Dialer/SMS/share screen Java compilation/JVM tests passed in run `47675243403`. [ ] Device handoff verification pending. No APK assembled.
- [ ] This is Android intent handoff, not SendBlue provider integration or background messaging.


## Explicit clipboard handoff (2026-12-06)
- [x] Added a user-tap clipboard paste action in SHIVAM chat; clipboard contents are not read automatically in the background.
- [x] Java compilation and JVM tests passed in run `47675334270`. [ ] Physical-device verification pending. No APK assembled.\n\n## Train Live Data integration (2026-12-06)\n- Added a fresh RailRadar HTTPS client with Bearer authorization header (key never placed in URL or logs), bounded timeouts, response-size cap, status/error handling, and Marathi summaries.\n- Integrated the Train Live Data screen with encrypted local CredentialStore entry `railradar_api_key`; user can save the API key on-device without committing it to GitHub.\n- Added direct queries for live train status, train schedule, live station board, and trains between station codes; retained official NTES website/app handoff and 139 dialer action as verification fallback.\n- Added nine JVM validation tests for supported query types and invalid inputs.\n- RailRadar is a third-party independent service, not Indian Railways/CRIS. The API vendor recommends server-side key storage; direct on-device use is less secure, so it is encrypted at rest but not equivalent to a server secret.\n- API key has not yet been entered in this new app and live API responses have not been verified. No APK assembled; device testing remains pending.\n