# Legacy SHIVAM source audit — first pass

Source branch inspected: `feature/shivam-gemini-api`.
Source files inspected: `frontend/src/App.tsx`, `api_server.py`, `tools_engine.py`.
This is a source inventory, not proof that these functions have been migrated or device-tested. Secrets and credential values are intentionally excluded.

## Frontend routes actually declared in App.tsx
- `/` → ChatPage (legacy app currently starts at Chat, not Dashboard)
- `/dashboard` → DashboardPage
- `/chat` → ChatPage
- `/settings` → SettingsPage
- `/get-started` → GetStartedPage
- `/data-sources` → DataSourcesPage
- `/agents` → AgentsPage
- `/logs` → LogsPage
- `/notes` → NotesPage
- `/photo-editor` → PhotoEditorPage
- `/smart-converter` → SmartConverterPage
- `/government-schemes` → GovernmentSchemesPage
- `/site-reminders` → SiteRemindersPage
- `/app-drawer` → AppDrawerPage
- `/site-management` → SiteManagementPage
- `/smart-calculator` → SmartCalculatorPage

## Backend GET/read endpoint inventory observed
- `/v1/file-manager`
- `/v1/smart-backup`
- `/v1/offline-status`
- `/v1/email-drafts`
- `/v1/calendar-events`
- `/v1/finance`
- `/v1/travel-plans`
- `/v1/workflows`
- `/v1/business-followups`
- `/v1/work-organizer`
- `/v1/self-learning`
- `/v1/digital-twin`
- `/v1/info`
- `/v1/smart-recall`
- `/v1/predictive-intelligence`
- `/v1/life-context`
- `/v1/missions`
- `/v1/time-optimizer`
- `/v1/knowledge-graph`
- `/v1/risk-predictor`
- `/v1/proactive-suggestions`
- `/v1/night-review`
- `/v1/smart-actions`
- `/v1/daily-briefing`
- `/v1/priority`
- `/v1/self-health`
- `/v1/attention-filter`
- `/v1/site-visits`
- `/v1/notes`
- `/v1/speech/tts/health`
- `/health`
- `/v1/models`
- `/v1/tools/web_search/credentials/status`
- `/v1/tools/{gemini|railway}/credentials/status`
- `/v1/tools`
- `/v1/cloud/status`
- `/v1/approvals/pending`
- Document download route: `/v1/documents/download/{uuid}`

## Backend write/action endpoint inventory observed
- `/v1/tools/{gemini|railway}/credentials` (credential operations; never commit secret values)
- `/v1/email-drafts`, `/v1/calendar-events`, `/v1/finance`, `/v1/travel-plans`, `/v1/quick-capture`, `/v1/workflows`
- `/v1/business-followups`
- `/v1/missions`
- `/v1/privacy/scan`
- `/v1/smart-backup`, `/v1/smart-backup/restore`
- `/v1/self-learning`
- `/v1/deep-research`
- `/v1/time-optimizer/reschedule`
- `/v1/knowledge-graph/link`
- `/v1/decision-memory`
- `/v1/reminders/action`
- `/v1/smart-reply`
- `/v1/converter/extract`
- `/v1/documents/create`
- `/v1/converter/convert`
- `/v1/tools/web_search/credentials`
- `/v1/site-visits`
- `/v1/government-schemes/search`
- `/v1/notes` (create/update/delete)
- `/v1/speech/synthesize`
- `/v1/approvals/{...}`
- `/v1/tools/execute`
- `/v1/chat/completions` (streaming chat / multimodal request handling)
- `/v1/notes/{uuid}` (PUT/DELETE)
- `/v1/tools/{gemini|railway}/credentials/{key}` and web-search credential delete

## Shared tool engine functions observed
- `get_current_time()`
- `get_system_info()`
- `get_available_tools()`
- `open_android_app(app_name)`
- `execute_tool(tool_name, arguments=None)`

## Next audit required
1. Inspect each route body and frontend page/component to capture request/response schemas and user-visible behavior.
2. Inspect the tool registry and list every callable tool (the route `/v1/tools` exposes this at runtime).
3. Map each feature to a fresh Android-native module and a supported remote API; do not copy legacy Wake Word service/model/assets.
4. Add feature tests and real-device verification before checking any migration box.

## New app checkpoint
The separate new-app branch now contains a first-pass expanded feature checklist and an Android Keystore AES-GCM utility for encrypting per-install provider secrets. The vault utility is not yet wired to a settings screen or API client, so credential setup is not yet a finished feature.


## Digital Twin and Smart Recall — detailed legacy behavior mapped

Inspected the legacy `api_server.py` handlers and helper functions on `feature/shivam-gemini-api`:

- `GET /v1/self-learning`: returns enabled state and up to the latest 200 entries.
- `POST /v1/self-learning`: requires `confirmed: true`; supports enable, disable (clears learned entries), add, and delete. Add requires enabled state, title length 2–80, value length 2–500, and category `preference`, `routine`, or `workflow`; the legacy `is_sensitive_memory` filter rejects password/passcode/API-key/secret/token/OTP and SHIVAM/JARVIS numbered secret-like values.
- `GET /v1/digital-twin`: returns disabled with zero entries until Self Learning is enabled; when enabled it returns entry count, category counts, latest 50 entries and `inference: false`.
- `GET /v1/smart-recall?q=...`: requires a query, searches notes and saved memory, and returns up to 10 notes and 10 memory matches.

Fresh Android implementation in `NEW_APP/`:
- `SelfLearningStore`: local SQLite equivalent for explicit consent, enable/disable-and-clear, add/delete, the same three allowed categories, title/value limits, and a 200-entry retention cap. It has no network path. Sensitive-data rejection is deliberately stricter than the legacy filter.
- `DigitalTwinStore`: separate user-managed offline profile with create/edit/delete.
- `SmartRecallStore`: local relevance-ranked search over notes, the manually maintained Digital Twin profile, and Self Learning entries only while enabled. It limits results to 10 per source and 30 total; search text is 2–100 characters.
- `MainActivity`: Digital Twin screen exposes profile CRUD, consent controls, learned-entry deletion and category counts; Smart Recall has a dedicated screen and is linked from Digital Twin and the module list.

Compatibility note: the new app deliberately keeps this data local rather than recreating the legacy JSON-file HTTP endpoints. No automatic inference or cloud synchronization is claimed. The feature's Java sources compile successfully and the automated JVM suite passes (10 tests: ranking plus Robolectric SQLite integration). The validation workflow runs `compileDebugJavaWithJavac` and `testDebugUnitTest` only; it does not assemble an APK. Static lint and real-device end-to-end verification on the user's POCO C55 / Android 14 remain pending.


## Work Organizer — next feature audit (2026-12-06)

Legacy source behavior confirmed in `api_server.py` for `GET /v1/work-organizer`:
- Reads the legacy task list from `tasks.json`.
- Skips malformed entries, completed tasks, and blank task titles.
- Returns a read-only list; it does not mutate or save task data.
- Truncates task titles to 500 characters.
- Assigns a suggested priority from title wording:
  - High: contains `आज`, `तातडी`, `लगेच`, `urgent`, or `deadline`.
  - Medium: contains `उद्या`, `लवकर`, `परवा`, `tomorrow`, or `soon`.
  - Normal: all other tasks.
- Sorts high, medium, then normal; preserves original list order within each priority.
- Supplies a reason and the generic next step `पुढची छोटी कृती ठरवा`.

Fresh Android implementation already present:
- `TasksStore` provides offline SQLite create, edit, complete/reopen, delete, and list operations.
- `MainActivity.showTasks()` exposes a basic CRUD screen.

Parity gap / planned scope before marking complete:
- Add explicit user-editable priority rather than relying only on title-word inference.
- Add due date and next-step fields, plus category/project grouping.
- Add filters for all / pending / completed and priority sorting.
- Show overdue and due-soon status without silently changing task state.
- Keep all data local and offline; no automatic actions or external sync.
- Add JVM/Robolectric tests for validation, migration, sorting/filtering, and CRUD.
- Update the feature checklist only after implementation and automated verification. Real-device testing remains a separate gate.


## Work Organizer — new implementation update (2026-12-06)
- Expanded `TasksStore` schema to v2 with category, explicit priority (high/medium/normal), next-step text, and optional due timestamp.
- Added additive SQLite migration from v1; old task title/details/completion/timestamps remain intact and new fields receive defaults.
- Updated task UI for create/edit, complete/reopen, delete, pending/completed/all filters, priority + due-date ordering, overdue and due-within-24-hours labels.
- Added Robolectric test source covering CRUD, status transitions, filtering, priority/date ordering, input validation, and v1-to-v2 migration.
- Latest-source GitHub Actions validation run `47603051077` completed successfully: Java compilation and `testDebugUnitTest` passed, including the four Work Organizer Robolectric test methods. No APK has been built. Real-device verification remains pending.


## Deep Research — next feature audit (2026-12-06)
Legacy `POST /v1/deep-research` behavior inspected in `api_server.py`:
- Requires explicit `confirmed: true` consent before any online search.
- Accepts a query of 3–500 characters; rejects empty/oversized requests and request bodies above 8 KB.
- Uses the stored Tavily web-search credential; missing credential is returned as a clear settings error. The secret is not expected in request content.
- Calls Tavily with basic search and up to 8 results, with an answer summary.
- Returns query, summary, findings/sources (title, content summary, URL), UTC generation time, and a note asking users to verify important findings in original sources.
- Maps invalid input/configuration to a client error, upstream HTTP failures to 502, and unexpected errors to a generic 500 response without exposing internals.

New-app implementation scope to build next:
- A dedicated Deep Research screen with explicit online-consent action, query validation, progress/error states, summary and source cards with open-source links.
- Use the app's secure credential settings for Tavily; never hardcode or log the key.
- Keep search optional and online-only; do not silently run it from chat or while idle.
- Add testable request/response parsing and validation; verify URL schemes before opening sources.
- Inspect whether the new app already has a reusable HTTPS client/credential API before adding a new network stack.
- No external search call can be validated without the user's private Tavily key; mock/unit tests should cover that path.


## Deep Research — new implementation progress (2026-12-06)
- Added `DeepResearchClient` using the existing HTTPS-only `ShivamApiClient` and the audited legacy routes.
- Added a dedicated screen with query length checks, an explicit consent dialog for every search, progress/error feedback, report summary, source cards, and opening only URLs with an HTTPS scheme and host.
- Added an encrypted local Tavily key field to private settings. After consent, the key is sent over HTTPS to the legacy credential endpoint, then the confirmed research request is sent. No key is hardcoded or logged.
- Extended API read timeout to 45 seconds for slower research responses.
- Added five JVM validation tests for valid input, missing/oversized keys, and query length boundaries.
- **Pending:** latest-source Java compile and unit-test workflow, live Tavily integration (requires the user's own key and configured HTTPS server), and real-device screen verification. No APK built.


## Deep Research — source/test verification update (2026-12-06)
- `DeepResearchClient` and the dedicated MainActivity screen compile successfully on the latest branch head.
- GitHub Actions validation run `47604348661` passed both `compileDebugJavaWithJavac` and `testDebugUnitTest`; the five Deep Research validator tests passed as part of the JVM suite.
- Validation does not assemble an APK. No APK was built.
- External Tavily request/response behavior has not been live-tested: that requires the user's private Tavily key and a correctly configured HTTPS SHIVAM server. The screen also still needs real-device verification.


## Agent Manager — next feature audit (2026-12-06)

Inspected the legacy `frontend/src/pages/AgentsPage.tsx`, its API client definitions in `frontend/src/lib/api.ts`, the WebSocket event hook, connector client, and schedule helper.

Observed user-facing Agent Manager capabilities and API contract surface:
- Agent list/detail, create from template, edit name/type/config, pause/resume, delete, run and recover.
- Per-agent tasks, channels/bindings, message history and streamed/immediate agent messages.
- Agent state/checkpoint, live progress events over `/v1/agents/events` WebSocket, execution traces and trace detail.
- Learning log and explicit learning trigger.
- Available tool/model discovery, recommended-model helper, tool credential save/status/delete.
- SendBlue channel verification, webhook registration, test-message and health flows.
- Connector listing and source connection are also imported by this screen; they are a separate connector feature and must not be silently counted as completed Agent Manager behavior.
- Schedule normalization and execution-instruction helpers are used by the agent launch/edit flow.

Legacy frontend API paths observed include:
- `/v1/managed-agents` and `/v1/managed-agents/{id}` (GET/POST/PATCH/DELETE)
- `/v1/managed-agents/{id}/pause`, `/resume`, `/run`, `/recover`, `/state`
- `/v1/managed-agents/{id}/tasks`, `/channels`, `/messages`, `/learning`, `/learning/run`, `/traces`, `/traces/{trace_id}`
- `/v1/agents/errors`, `/v1/agents/events` (WebSocket), `/v1/templates`, `/v1/tools`, `/v1/models`, `/v1/recommended-model`
- `/v1/tools/{tool}/credentials` and credential status/delete routes
- `/v1/channels/sendblue/{verify|register-webhook|test|health}`

Important implementation blocker:
- The inspected legacy frontend calls the above routes, but these managed-agent route handlers were not found in the inspected repository-level `api_server.py`, `jarvis.py`, or `tools_engine.py`. The frontend is therefore not sufficient evidence for server-side validation, persistence rules, task schemas, event payloads, or tool execution safety.
- Do not implement a fake local Agent Manager or claim parity from UI labels alone. Before coding, locate the actual backend/runtime source or establish the supported remote API contract, then map each action and permission/error path.
- No Agent Manager code has been changed in the new app yet. This audit is discovery only.


## Agent Manager — new local implementation (2026-12-06)

The first independent on-device slice is now present:
- `AgentStore`: app-private SQLite agent profiles (name, instructions, model, enabled state) and ordered per-agent conversation history; create/edit/enable-disable/delete/clear-history operations; input validation.
- `GeminiClient.sendAgent`: direct HTTPS Gemini request with API key in `x-goog-api-key`, agent instructions in `systemInstruction`, and recent user/model turns. No key in URL or logs.
- `MainActivity`: Agent list, create/edit, enable/disable, delete, clear conversation, and agent-specific chat UI. Explicitly informs the user that agents do not have phone-action or external-service permissions.
- `AgentStoreTest`: four Robolectric tests for profile lifecycle, message ordering/history clearing, validation, and deletion/list ordering.

Parity boundary:
- This is a real, locally stored, Gemini-backed conversational agent, not a simulation of the missing legacy orchestrator.
- Legacy scheduled autonomous runs, budget/token accounting, tasks/findings/checkpoints, channels, SendBlue, tool credential management and execution, WebSocket progress events, learning triggers/logs, and trace detail are not implemented yet.
- No automatic tool execution or background work has been added. These require explicit safe execution contracts and permissions rather than silently inferring them from the legacy frontend.
- Latest-source GitHub Actions run `47605512643` passed `compileDebugJavaWithJavac` and `testDebugUnitTest`; all four AgentStore Robolectric test methods passed. This is source/JVM validation only, not a phone test or APK build.


### Agent task and run history extension (2026-12-06)
- Agent database schema version 2 adds private `agent_tasks` and `agent_runs` tables. Upgrade from schema v1 is additive and preserves existing agent profiles/messages.
- User can create task descriptions, mark tasks pending/active/completed/failed, delete tasks, and manually run a task with the configured Gemini-backed agent instructions.
- Each run is recorded with status, task description, start/finish timestamps, generated output or error. History screen displays up to 100 recent runs.
- Task execution is a single Gemini text-generation request. It does not execute tools, phone actions, connectors, channel delivery, autonomous schedules, or background tasks.
- New Robolectric tests cover task CRUD/status, successful and failed run persistence, and v1-to-v2 migration. GitHub Actions runs `47605895408` (Agent UI/source) and `47605916651` (task/run persistence and migration) both passed Java compilation and JVM unit tests. This is source/JVM validation only; no APK was assembled and no phone test was performed.


## Agent Manager — expanded local implementation (2026-12-06)
- Agent DB schema v3 adds schedules, consented learning records, trace events, channel preferences and a fixed tool allowlist. Migrations from v1/v2 are additive and preserve existing records.
- AndroidX WorkManager persists scheduled Agent jobs. A scheduled job runs the selected Agent's Gemini text prompt, stores the result in Run History, writes trace events, and re-enqueues recurring work after each attempt. Repeat intervals are at least 15 minutes. Agent pause cancels pending scheduled work; resuming re-enqueues it.
- Learning Log requires explicit consent for every saved entry, rejects common secret/identity-number patterns, caps history at 200 entries per Agent, and allows deleting entries. A completed run can be saved only after a confirmation prompt.
- Trace History stores run start/completion/failure and schedule start/completion/failure events.
- Channels provide in-app Run History and opt-in Android notifications. SendBlue is intentionally not represented as connected: the legacy frontend exposes verification/webhook/test/health API paths, but matching backend handlers were not found in the inspected source. No live outbound message can be safely implemented without a verified server contract.
- Secure local tool allowlist includes only local clock, notes search and pending task listing. Tools are read-only, globally enabled/disabled for the app, require the user to run a task or enable a schedule, and filter sensitive note/task text before including context in Gemini requests. No arbitrary command execution, external HTTP tool or phone action is allowed.
- GitHub Actions run `47606980748` passed `compileDebugJavaWithJavac` and `testDebugUnitTest` after the sensitive-data filter, WorkManager scheduling, UI and tool-executor changes. The AgentStore test class now has nine Robolectric test methods covering profile/history, task/run persistence, schedule lifecycle, learning consent/sensitive-data rejection, trace/channel/tool allowlisting and v1 migration. Validation does not assemble an APK and does not verify actual device scheduling, Android notification delivery or live Gemini calls.


## Legacy API-client feature inventory — expanded audit (2026-12-06)

The old `frontend/src/lib/api.ts` exports the following callable feature groups. This inventory is intentionally broader than the original 50-tile list because some features were exposed only through the chat, desktop dashboard, or API client.

### Runtime, models and telemetry
- `initApiBase`, `getSetupStatus`, `startBackend`, `resetInferenceSource`
- `fetchModels`, `fetchRecommendedModel`, `pullModel`, `deleteModel`, `preloadModel`
- `fetchSavings`, `fetchServerInfo`, `checkHealth`, `fetchEnergy`, `fetchTelemetry`, `fetchTraces`
- `getCloudKeyStatus`, `saveCloudKey`, `fetchAvailableTools`, `fetchToolCredentialStatus`, `saveToolCredentials`, `deleteToolCredential`

### Voice, chat and research
- `transcribeAudio`, `synthesizeSpeech`, `fetchTtsHealth`, `fetchSpeechHealth`
- Streaming chat/SSE, message attachment and multimodal handling in `ChatArea.tsx` / `InputArea.tsx`
- `runDeepResearch`, `createSmartReply`

### Agents, schedules, channels and traces
- `fetchManagedAgents`, `fetchManagedAgent`, `createManagedAgent`, `updateManagedAgent`, `deleteManagedAgent`, `pauseManagedAgent`, `resumeManagedAgent`
- `fetchAgentTasks`, `createAgentTask`, `fetchAgentChannels`, `bindAgentChannel`, `unbindAgentChannel`
- `fetchTemplates`, `runManagedAgent`, `recoverManagedAgent`, `fetchAgentState`, `sendAgentMessage`, `askAgent`, `fetchAgentMessages`, `fetchErrorAgents`
- `fetchLearningLog`, `triggerLearning`, `fetchAgentTraces`, `fetchAgentTrace`

### Memory, productivity and intelligence
- `getMemoryStats`, `searchMemory`, `storeMemory`, `indexMemoryPath`, `getMemoryConfig`
- `fetchDailyBriefing`, `fetchPriorityBriefing`, `fetchProactiveSuggestions`, `fetchSmartRecall`, `fetchNightReview`, `fetchSmartActions`
- `fetchTimeOptimizer`, `rescheduleOptimizedReminder`, `fetchRiskPredictor`, `fetchSelfLearning`, `updateSelfLearning`, `fetchDigitalTwin`, `fetchAttentionFilter`, `fetchSelfHealth`
- `fetchKnowledgeGraph`, `saveKnowledgeGraphLink`, `saveDecisionMemory`, `actOnReminder`, `fetchWorkOrganizer`

### Personal data and business modules
- `fetchNotes`, `createNote`, `updateNote`, `deleteNote`
- `fetchSiteVisits`, `createSiteVisit`, `searchGovernmentSchemes`
- `fetchBusinessFollowups`, `createBusinessFollowup`, `completeBusinessFollowup`
- `fetchShivamEmailDrafts`, `saveShivamEmailDraft`, `fetchShivamCalendar`, `addShivamCalendarEvent`
- `fetchShivamFinance`, `addShivamFinance`, `fetchShivamFileManager`
- `fetchShivamTravelPlans`, `addShivamTravelPlan`, `fetchShivamWorkflows`, `createShivamWorkflow`, `updateShivamWorkflowStep`, `deleteShivamWorkflow`
- `createSmartDocument`

### External connectors and messaging
- `frontend/src/lib/connectors-api.ts`: `listConnectors`, `getConnector`, `connectSource`, `startServerOAuth`, `disconnectSource`, `disconnectSourceUntilComplete`, `getSyncStatus`, `triggerSync`
- SendBlue: `sendblueVerify`, `sendblueRegisterWebhook`, `sendblueTest`, `sendblueHealth`

### UI-only / native feature surfaces discovered
- Chat attachment controls include file, camera, image, scan/vision, document and clipboard entry points; also phone contact/call/message, YouTube search, app open/reopen, and current-location plugin hooks.
- Photo Editor has local image adjustments (brightness, contrast, saturation), rotate, horizontal/vertical flip, crop ratios, text overlay and export.
- Smart Travel Planner has car/bike/bus/train/flight/walk modes, trip notes and checklists, plus a native navigation bridge.
- Smart Workflow Automation includes templates for site visits, client follow-up and daily routine, with step lifecycle actions.
- Energy Dashboard reads energy samples and telemetry; Cost Comparison displays estimated cloud-provider token costs against recorded savings.
- Trace Debugger exposes per-run step type, duration and structured trace data.
- App Drawer queries installed launchable apps and opens a selected app.
- Smart Business Assistant manages client/project follow-ups.

### Confirmed parity gaps to keep open (not marked complete)
- Photo Editor (must preserve original identity/face if AI styling is ever added; basic local editing is a separate scope).
- Smart Travel Planner (trip CRUD, mode, checklist and navigation handoff).
- Workflow Automation (templates, step completion/update/delete, scheduling/trigger rules and approval gates).
- Smart Document creation, download, extraction and conversion.
- Full connector lifecycle/OAuth/sync; Gmail, Drive, Calendar and Slack provider adapters.
- SendBlue verification, webhook registration, test and health.
- Chat streaming, transcription, attachment/vision/clipboard/contact/location/app actions.
- Model catalogue, pull/delete/preload and inference-source setup; energy/savings/telemetry/trace dashboard.
- Memory indexing/configuration/statistics, conflict detection and backup-integrity tools.
- Predictive Intelligence, Life Context, Proactive Suggestions and Smart Actions.
- Offline status, cloud status, setup/reset, full health and TTS health checks.

A feature is only marked complete in `FEATURE_INVENTORY.md` after its implementation and automated tests exist. Real-device checks and provider credentials remain separate gates.
