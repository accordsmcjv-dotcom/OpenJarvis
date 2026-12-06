# SHIVAM Legacy Parity Audit — Read-only Source Map

Audit source: legacy branch `feature/shivam-gemini-api`, primarily `api_server.py`, `frontend/android/app/src/main/python/tools_engine.py`, and frontend page/component inventory. This document records discovered interfaces; it does not claim every endpoint has a new-app equivalent.

## Legacy HTTP surface discovered

### GET / status and read APIs
- `/health`, `/v1/speech/tts/health`
- `/v1/models`
- `/v1/tools`
- `/v1/tools/web_search/credentials/status`
- `/v1/tools/{gemini|railway}/credentials/status`
- `/v1/cloud/status`
- `/v1/approvals/pending`
- `/v1/file-manager` — read-only listing of generated documents, memory backups and allowlisted personal-data files
- `/v1/smart-backup` — backup listing
- `/v1/documents/download/{document_id}`
- `/v1/notes/{uuid}` — note detail/read route
- static-file fallback (must remain path-safe)

### POST / write and action APIs
- Credentials: `/v1/tools/{gemini|railway}/credentials`, `/v1/tools/web_search/credentials`
- Personal productivity: `/v1/email-drafts`, `/v1/calendar-events`, `/v1/finance`, `/v1/travel-plans`, `/v1/quick-capture`, `/v1/workflows`, `/v1/business-followups`, `/v1/missions`, `/v1/decision-memory`, `/v1/notes`
- Safety and memory: `/v1/privacy/scan`, `/v1/smart-backup`, `/v1/smart-backup/restore`, `/v1/self-learning`, `/v1/knowledge-graph/link`
- Assistant and automation: `/v1/deep-research`, `/v1/time-optimizer/reschedule`, `/v1/reminders/action`, `/v1/smart-reply`, `/v1/tools/execute`, `/v1/chat/completions`
- Documents and conversion: `/v1/documents/create`, `/v1/converter/extract`, `/v1/converter/convert`
- Local and public data: `/v1/site-visits`, `/v1/government-schemes/search`
- Voice: `/v1/speech/synthesize`
- Approvals: `/v1/approvals/{id}/...` action family (individual action names require a separate full branch audit)

### PUT / DELETE / other mutation routes
- Notes: `/v1/notes/{uuid}` update/delete handlers
- Credentials: `/v1/tools/{gemini|railway}/credentials/{GEMINI_API_KEY|RAILRADAR_API_KEY}` delete
- Tavily credential deletion: `/v1/tools/web_search/credentials/TAVILY_API_KEY`
- Approval action family under `/v1/approvals/`

## Legacy Android callable tools discovered
1. `get_current_time`
2. `get_system_info`
3. `get_available_tools`
4. `smart_calculate`
5. `smart_unit_convert`
6. `get_weather`
7. `web_search`
8. `railway_lookup`
9. `search_memory`
10. `save_memory_item`
11. `update_memory_item`
12. `forget_memory_item`
13. `memory_dashboard`
14. `detect_memory_conflicts`
15. `recall_conversation_context`
16. `preview_memory_backup`
17. `memory_integrity_check`
18. `list_memory_backups`
19. `add_note`
20. `list_notes`
21. `search_notes`
22. `delete_note`
23. `open_android_app` (requires user approval)

## Parity status snapshot

- Fresh implementation already present in the new app: local notes, reminders, tasks, finance, calendar, goals, business follow-ups, decision memory, digital twin/self-learning, smart recall, privacy scan, deep research client, agent manager, Swapnil J speech client, and the SAF file-reference manager.
- The SAF file manager is deliberately permission-scoped: users select files through Android's system picker. It does not scan all device storage or delete originals.
- Still not equivalent / pending: full backup/restore, email drafts, travel plans, site visits and site reminders, workflow automation, knowledge graph, predictive/risk/proactive features, full approvals, government-scheme live search, document generation/conversion, railway live lookup, weather integration, external provider connectors, complete tool registry, complete Android app launching, and the full legacy chat/streaming/voice lifecycle.
- Wake Word remains a separate fresh implementation track. No old KWS model or service is to be copied; a trained SHIVAM model and end-to-end screen-off capture loop are still missing.
- A route's presence in this audit means it was found in source, not that its behavior has been recreated or tested.

## Next audit work
- Inspect all route handler request/response schemas and auth/approval gates.
- Inspect each legacy frontend page and component for behavior not represented by the route list.
- Map each callable tool to a fresh local implementation or explicitly consented HTTPS provider.
- Add feature-level tests before marking any item complete.


## Legacy frontend page and dashboard inventory (second pass)
Pages found on the read-only branch:
- `AgentsPage.tsx`
- `AppDrawerPage.tsx`
- `ChatPage.tsx`
- `DashboardPage.tsx`
- `DataSourcesPage.tsx`
- `GetStartedPage.tsx`
- `GovernmentSchemesPage.tsx`
- `LogsPage.tsx`
- `NotesPage.tsx`
- `PhotoEditorPage.tsx`
- `SettingsPage.tsx`
- `SiteManagementPage.tsx`
- `SiteRemindersPage.tsx`
- `SmartCalculatorPage.tsx`
- `SmartConverterPage.tsx`

Dashboard component group:
- `CostComparison.tsx`
- `EnergyDashboard.tsx`
- `SmartBusinessAssistant.tsx`
- `SmartFileManager.tsx`
- `SmartPersonalTools.tsx`
- `SmartTravelPlanner.tsx`
- `SmartWorkflowAutomation.tsx`
- `TraceDebugger.tsx`

Additional audit note: the frontend API client exposes further behavior beyond the server route list, including managed-agent lifecycle, agent tasks/channels/messages/templates, SendBlue verification/webhooks/health, savings, memory stats/config/indexing, approval actions, proactive suggestions, smart actions, risk predictor, self-health, attention filter, knowledge graph, email drafts, travel plans and workflow-step lifecycle. Each needs schema-level review before declaring parity.


## Migration status refresh — 2026-12-06

The following items from the earlier pending list have since been implemented in the independent Android app (automated validation status is shown separately in `FEATURE_INVENTORY.md`):
- Email Drafts — local drafts and explicit mail-app handoff; no Gmail mailbox access.
- Approval Manager — local pending/approved/rejected records; approval does not execute an action.
- Knowledge Graph — user-authored local relationships; no automatic inference.
- Risk Predictor — local heuristic signals for overdue/near-due tasks, reminders and past planned site visits; source validation passed.
- Proactive Suggestions — local next-step prompts with optional handoff to the approval queue; source validation passed.
- Predictive Intelligence — local pending-task and 72-hour reminder view; implementation and tests added, latest cumulative validation still pending.

The following previously listed items must therefore be removed from the open backlog: Email Drafts, Approval Manager and Knowledge Graph. Risk Predictor and Proactive Suggestions are no longer unimplemented; retain their real-device verification gate. Predictive Intelligence remains pending until its latest-source workflow passes.

### Confirmed unimplemented or incomplete areas after this refresh
- Life Context local cross-feature search is implemented; global legacy chat-history indexing remains open.
- Smart Actions now creates approval-gated prompts; actual external action execution and complete legacy approval lifecycle remain open.
- Local travel records, transport modes, checklist and Google Maps handoff are implemented; live route/transit data and in-app navigation remain open.
- Local workflow templates and step lifecycle are implemented; background triggers, schedules and external integrations remain open.
- PDF/TXT/CSV Document Studio is implemented; DOCX/XLSX extraction/generation and AI summarization remain open.
- Basic local photo adjustments and export are implemented; crop, layers and selective editing remain open.
- External connector lifecycle and provider adapters (Google Drive, Gmail, Calendar, Slack).
- SendBlue verification/webhooks/health.
- Marathi push-to-talk, clipboard paste, Dialer/SMS/share handoffs and app launcher are implemented; streaming, full transcription, chat attachments/vision, contact picker, location actions and complete app-control lifecycle remain open.
- Model catalogue, pull/delete/preload and inference-source management.
- Local device telemetry and cost comparison are implemented; server energy/token telemetry, savings dashboard and full trace debugger remain open.
- Local Memory Dashboard and exact-title conflict candidates are implemented; global vector indexing/configuration, semantic conflict detection and complete legacy memory stats remain open.
- Offline Status and Cloud Status with opt-in Gemini check are implemented; remote server health, full setup/reset lifecycle and offline AI fallback remain open.
- New offline wake-word model, capture/recognition loop, foreground service, lock-screen behavior and device validation.

This is a source-to-new-app gap list, not a promise that every legacy integration should be enabled by default. External accounts, credentials, permissions and user consent remain required.


## Further implementation update — 2026-12-06

Additional legacy intelligence endpoints now have independent local equivalents:
- Predictive Intelligence — implemented and cumulative source validation passed in run 47672558593.
- Life Context — local cross-feature search implemented and source validation passed in run 47672742624; it searches saved Agent messages, not the legacy global chat-history file.
- Smart Actions — local approval-gated prompts implemented; unit tests passed in run 47672803268. Integrated-screen validation is still running.
- Risk Predictor and Proactive Suggestions — prior source validation runs 47672190637 and 47672403199 passed.

These five features are no longer missing at the code level. Real-device verification remains open. Keep global conversation-history indexing as a distinct parity gap.


## Productivity and media parity update — 2026-12-06

- Smart Travel Planner now has a private SQLite trip list, origin/destination/date/mode, notes, packing checklist and explicit Google Maps handoff. Source validation passed in runs 47673181579 and 47673228606. Live train schedules, live route estimates and turn-by-turn in-app navigation remain separate gaps.
- Smart Workflow Automation now has Site Visit, Client Follow-up, Daily Routine and custom checklist workflows with step completion and deletion. Source validation passed in run 47673338903. Background triggers, timed automation and external side effects remain disabled/not implemented.
- Photo Editor now has local image selection, global brightness/contrast/saturation, rotation, flip, optional text overlay and export to a new JPEG. It does not regenerate or retouch faces and never overwrites the source image. Cumulative Java compilation/JVM validation passed in run 47673911249; physical image import/export verification remains pending. Advanced crop/layers/selective edits remain gaps.

The basic local implementations are no longer absent, but the listed advanced/provider/device capabilities remain open and must not be represented as full parity.


## Additional parity work — 2026-12-06

- Document Studio: local TXT/CSV import and PDF/TXT/CSV export added. Source validation passed in run 47673911249. DOCX/XLSX and AI summarization remain open.
- Memory Dashboard: bounded counts across local stores added; source validation passed in run 47674410659. This is not the legacy global vector-memory index or full conversation history.
- Weather: Open-Meteo current conditions screen added with Badnera default and Shrirampur option; current weather code tests passed in run 47674544550. Integrated UI compile/device validation pending; forecast and alert parity remain open.
- Train Live Data: official NTES handoff added for Spot Your Train, Live Station, Train Schedule and station-pair enquiries. Official CRIS/Indian Railways pages provide near-real-time train status and station display information; SHIVAM does not scrape or fabricate this data. Direct in-app NTES API integration remains open.
- Cost Comparison: local Finance expenses grouped by category and sorted by amount; tests and integrated screen validation pending.
- Device telemetry: added network, ringer, headset, screen/lock, thermal and DND state to local diagnostics; latest-source validation pending.

## Still genuinely open or requiring provider/device work

- New offline SHIVAM wake-word model, capture loop, microphone foreground service, lock-screen behavior and phone testing.
- Full Marathi voice input/transcription and complete conversation streaming lifecycle.
- Direct in-app live train status/platform/schedule API; current NTES handoff opens the official service.
- Gmail, Google Drive, Google Calendar and Slack OAuth/API connectors, including account consent and sync.
- SendBlue account verification, webhooks, health and channel delivery.
- Full legacy file ingestion/indexing, PDF/DOCX/XLSX extraction and AI document summarization.
- Full photo editor crop, layers and selective editing.
- Global legacy conversation-history indexing, vector memory index, memory conflict detection and backend memory stats/configuration.
- Background workflow triggers and timed external actions.
- Full energy telemetry/usage reporting, server model token/energy stats and trace dashboard parity.
- Local model catalogue, download/preload/delete and inference-source management; not yet supported by this app's runtime.
- Real-device verification of all Android permissions, services, imports/exports, external handoffs and screen states.

These remain explicit gaps; the current local equivalents must not be described as complete legacy parity.


## Validation refresh — 2026-12-06

- Integrated Badnera/Shrirampur weather screen passed Java compilation and JVM tests in run 47674616812; weather-code tests passed in 47674544550. Physical network test pending.
- Official NTES handoff passed Java compilation and JVM tests in run 47674664196. Direct in-app NTES data integration remains pending.
- Cost Comparison category tests passed in 47674697510 and integrated screen passed in 47674712167.
- Expanded Android device telemetry passed Java compilation/JVM tests in 47674759654; battery temperature, voltage and charging source additions passed in 47674983333.
- Memory Dashboard passed Java compilation/JVM tests in 47674410659.
- Document Studio passed Java compilation/JVM tests in 47673911249.
- Memory conflict review and Cloud Status/Gemini test are newly added; their latest validation runs are still in progress.

- Memory Conflict Scan now compares same-title local Notes, Digital Twin and consented learning entries; scanner tests passed in run 47674812402 and integrated screen passed in 47674827455. This is a bounded exact-title candidate detector, not semantic contradiction analysis.

- Cloud Status now shows validated network and whether Gemini/Tavily/ElevenLabs keys are stored; a user-tap minimal Gemini connection test passed source validation in run 47674887512. Physical API verification still requires a configured key and device.


## Further Android handoff work — 2026-12-06

- Marathi push-to-talk input is now integrated into SHIVAM chat through Android's installed speech-recognition activity; source validation passed in run 47674949287. It is not continuous/offline wake-word listening.
- Calendar events can be handed to the phone's Calendar provider with title, description, location and start/end time; cumulative source validation passed in run 47675167802. This remains one-way user-confirmed handoff, not Google OAuth sync.
- Communication Tools now prepare a dialer call, SMS draft or Android share action after explicit user taps; tests passed in 47675228674 and integrated screen validation passed in 47675243403. This does not send messages automatically and is not SendBlue integration.
- Database lifecycle cleanup closes the new Travel Planner and Workflow stores when the activity is destroyed; the attempted FileVault close was reverted because that store does not expose a close method.

- Communication Tools provides explicit user-confirmed Dialer, SMS composer and Android share handoffs; SendBlue remains a separate provider integration gap.
- SHIVAM chat now offers explicit clipboard paste; cumulative source validation passed in run 47675334270. It does not read the clipboard automatically or in the background.
