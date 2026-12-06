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
