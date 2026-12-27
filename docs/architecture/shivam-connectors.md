# SHIVAM Connector Integration Notes

This document records the current Main-native integration contract for connector features carried by PRs #76–#79 and #115–#116.

## Data-source connectors

| Connector | Main integration | Authentication / scope |
|---|---|---|
| Evernote ENEX | Read-only local .enex folder indexing; refuses files over 25 MB and archives over 500 notes rather than silently truncating | Select the folder containing exports |
| Todoist | Read-only task sync with bounded pagination | Personal API token |
| Microsoft To Do | Read-only Microsoft Graph task-list/task sync; validates every pagination URL against graph.microsoft.com | Microsoft Entra OAuth; delegated Tasks.Read |
| OneDrive | Read-only root metadata sync; text-file upload is a separate approval-gated tool | Microsoft Entra OAuth; delegated Files.ReadWrite |
| Google Keep | Read-only note sync; skips trashed notes and bounds pagination | Google OAuth; Keep API read-only scope |
| Google Sheets | Read-only spreadsheet/tab indexing with fixed A1:T100 ranges; row append is a separate approval-gated tool | Google OAuth; Sheets read/write scope |
| Trello | Read-only board/card indexing using signed OAuth 1.0a requests | Server TRELLO_API_KEY and TRELLO_API_SECRET; connect with the OAuth access token and access-token secret separated by a colon |

All of these use Main's BaseConnector, ConnectorRegistry, Document, sync-status and /v1/connectors lifecycle. The old service_connectors.py, duplicate Android Python copies and legacy AgentsPage are not copied.

## Approval-gated action tools

| Tool | Action | Guard |
|---|---|---|
| github_project_read | Read authorized repositories, issues, pull requests and workflow runs | Fixed GitHub API host; GITHUB_TOKEN; bounded result counts |
| github_create_issue | Create an issue | requires_confirmation=True; repository/title/body/labels validated |
| trigger_zapier_webhook | Send an explicit event to a Catch Hook | requires_confirmation=True; HTTPS hooks.zapier.com only; payload capped at 20 KB |
| control_home_assistant_tv | Turn on/off, set volume or select source for a media player | requires_confirmation=True; private numeric LAN IP only; fixed media-player service allowlist |
| google_sheets_append_rows | Append rows to a spreadsheet | requires_confirmation=True; A1 range, row/cell counts and payload size validated |
| onedrive_upload_text_file | Upload small text/Markdown/CSV/JSON file to root | requires_confirmation=True; safe filename, 1 MB cap and fixed Graph host |

Set GITHUB_TOKEN, SHIVAM_ZAPIER_WEBHOOK_URL, SHIVAM_HOME_ASSISTANT_URL and SHIVAM_HOME_ASSISTANT_TOKEN only in the server's protected environment. Do not commit credentials.

## Security alignment

- Agent authorization stays on Main's CapabilityPolicy, ToolExecutor and interactive requires_confirmation gate.
- Telegram supports exact allowed_chat_ids and allowed_user_ids.
- Write-capable external actions above require interactive approval.
- No connector performs background clipboard reads or sends device telemetry to a remote server.

## Validation boundary

CI/native compilation is required before merge. Live Google, Microsoft, Todoist, Trello, GitHub, Zapier and Home Assistant access requires the corresponding user's accounts and credentials. Real Android notification, reboot, locked-screen and OEM behaviour must be checked on a physical device after the user installs an APK. This integration does not build an APK.