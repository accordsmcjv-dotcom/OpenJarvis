# SHIVAM service connectors

The Agent Manager > Messaging Channels panel includes account authorization for the following services:

- Google: Gmail, Calendar, Meet (Calendar events), Drive, Contacts, Tasks, Photos Picker, YouTube, Google Keep (Workspace read-only), and Maps API key.
- Microsoft: Outlook (mail/calendar), OneDrive, and Microsoft To Do (read-only task lists).
- Slack, Discord, Notion, GitHub, and Zoom.
- Home Assistant, WhatsApp Cloud API, Facebook Pages, and Instagram Professional (Meta OAuth).
- Dropbox, Asana, Spotify, Jira, GitLab, and Linear (OAuth 2.0).
- Twilio (Account SID/Auth Token) and iCloud CalDAV (Apple ID app-specific password).
- Telegram remains on its existing Bot API connector.

## OAuth server configuration\n\nAlso set `SHIVAM_CONNECTOR_REDIRECT_BASE` to the public base URL of the SHIVAM API (no trailing slash). It is used to allowlist the exact OAuth callback URI and prevent redirect-code theft.

Set the following environment variables on the SHIVAM API host. Never commit values to Git:

- Google: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`
- Microsoft: `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`
- Slack: `SLACK_CLIENT_ID`, `SLACK_CLIENT_SECRET`
- Discord: `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`
- Notion: `NOTION_CLIENT_ID`, `NOTION_CLIENT_SECRET`
- GitHub: `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`
- Zoom: `ZOOM_CLIENT_ID`, `ZOOM_CLIENT_SECRET`
- Dropbox: `DROPBOX_CLIENT_ID`, `DROPBOX_CLIENT_SECRET`
- Asana: `ASANA_CLIENT_ID`, `ASANA_CLIENT_SECRET`
- Spotify: `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`
- Jira: `JIRA_CLIENT_ID`, `JIRA_CLIENT_SECRET`
- Jira: `JIRA_CLIENT_ID`, `JIRA_CLIENT_SECRET`
- GitLab: `GITLAB_CLIENT_ID`, `GITLAB_CLIENT_SECRET`
- Linear: `LINEAR_CLIENT_ID`, `LINEAR_CLIENT_SECRET`
- Linear: `LINEAR_CLIENT_ID`, `LINEAR_CLIENT_SECRET`
- Meta (Facebook Pages and Instagram): `META_APP_ID`, `META_APP_SECRET`
- Trello OAuth 1.0a: `TRELLO_API_KEY`, `TRELLO_API_SECRET`

Register the exact callback URI shown by the app/API host for each provider:
`<SHIVAM_API_BASE>/v1/connectors/<connector_id>/oauth/callback`

OAuth uses a random state and PKCE verifier with a ten-minute state lifetime. Providers may require their own app review, verification, organization admin approval, or publishing before personal accounts can authorize.

## Manual credentials

- Google Maps: API key with the required Maps/Geocoding API enabled and billing configured.
- Home Assistant: private-LAN IP address and a long-lived access token. Only literal RFC1918/ULA LAN IP addresses on port 8123 (HTTP/HTTPS) or HTTPS 443 are accepted; hostnames, public IPs, loopback and metadata addresses are rejected.
- WhatsApp Cloud API: Meta access token and WhatsApp Phone Number ID. This is the official Cloud API, not a direct link to the WhatsApp consumer/business mobile app.
- Facebook Pages and Instagram Professional: `META_APP_ID`, `META_APP_SECRET`, and the exact OAuth callback URLs. Instagram must be a Professional (Business/Creator) account linked to a Facebook Page. Meta app permissions/review and business verification may be required before publishing or messaging permissions are granted. Meta long-lived user tokens eventually expire and may require reauthorization.
- Twilio: Account SID and Auth Token; the connection check reads the account resource only.
- iCloud CalDAV: Apple ID and an app-specific password; this is limited to CalDAV connectivity, not full iCloud Drive/Photos access.

Enter credentials only in the SHIVAM app. The API stores them in the local credentials file with restrictive OS file permissions (0600 where supported); status and catalog endpoints never return secret values. This is file-permission protection, not encryption at rest. Protect the device and its app data accordingly.

## Current implementation boundary

This change provides the connector catalog, OAuth/API-key setup, local credential storage, disconnect, and provider connection checks. Gmail now supports explicit user-composed plain-text email sending through the Gmail API; WhatsApp text sending and Facebook/Instagram publishing have dedicated actions described below. Dropbox, Asana, Spotify, Jira, GitLab, and Linear use OAuth 2.0; Twilio uses account credentials; iCloud support is limited to CalDAV connectivity. Trello now uses a dedicated OAuth 1.0a request-token/authorization/access-token flow and a signed account connection check. Alexa Smart Home device integration is intentionally excluded from SHIVAM scope. Other provider business actions (editing calendar events, uploading files, and more) still need dedicated API adapters and tests. Live account verification requires the user's own provider credentials and consent; no real secrets are needed in GitHub CI.

## Messaging and publishing actions

The SHIVAM Agent Manager > Personal service connectors panel exposes these account actions after credentials are configured:

- Gmail: send a plain-text email with `POST /v1/connectors/google_gmail/send` and JSON `{"to":"person@example.com","subject":"Hello","body":"Message text"}`. The UI asks for confirmation before sending. The Google OAuth grant must include the Gmail modify scope; users must review recipient, subject, and body before confirming.
- Google Calendar: create a user-confirmed event with `POST /v1/connectors/google_calendar/create` and JSON `{"summary":"Planning","description":"Review","start":"2026-12-20T10:00:00+05:30","end":"2026-12-20T11:00:00+05:30"}`. Start/end must be ISO 8601 timestamps with timezone; the UI converts the device-local date/time to UTC and asks for confirmation before creating the event.
- WhatsApp: send a text message with `POST /v1/connectors/whatsapp/send` and JSON `{"to":"919876543210","text":"Hello"}`. The recipient must have opted in, and WhatsApp's customer-service window/template rules still apply.
- Facebook Pages: publish a text post with `POST /v1/connectors/facebook_pages/publish` and JSON `{"page_id":"PAGE_ID","message":"Hello"}`. The authorized user must have a Page role and publish permission.
- Instagram Professional: publish a single image with `POST /v1/connectors/instagram_business/publish` and JSON `{"page_id":"PAGE_ID","image_url":"https://public.example/image.jpg","caption":"Hello"}`. The image URL must be publicly reachable over HTTPS; the Instagram Professional account must be linked to the selected Facebook Page. Video, carousel, stories, inbox messaging and comment moderation are not included in this action adapter.

These actions make real provider API calls and can publish/send externally. They require the user's explicit action in the SHIVAM UI. Provider review, scopes, business verification, recipient opt-in, rate limits and content policies still apply. Automated tests mock provider responses; a live send/post must be verified with the user's own authorized accounts.

Gmail sending uses the authorized Google OAuth access token and the Gmail API `users.messages.send` endpoint. It sends only after the user explicitly presses Send and confirms the recipient/content in the SHIVAM UI. Automated tests mock the provider API; live delivery requires the user's Google OAuth client configuration, authorized Gmail account, and any Google OAuth verification/consent requirements.

## WhatsApp app handoff and Business Coexistence

- Regular WhatsApp is supported as a user-controlled handoff from the SHIVAM Agent Manager panel. SHIVAM opens the official `wa.me` link with a prefilled draft; the user reviews and sends it in WhatsApp. This does not grant access to personal chat history, contacts, incoming messages, or background sending.
- WhatsApp Business Cloud API remains a separate integration and sends through the configured Cloud API credentials.
- Keeping the same number active in both WhatsApp Business App and Cloud API (Coexistence) is **not yet activated by this repository configuration**. It requires Meta Tech Provider/Solution Partner eligibility, an approved Embedded Signup configuration that enables the Coexistence flow, session logging, and a webhook that handles the Coexistence events. A successful signup and authorized sync are required before SHIVAM can report it connected.
- Do not use unofficial WhatsApp Web automation, reverse-engineered clients, or scraping as a substitute for the official APIs.


## Google Contacts read-only access

After authorizing Google Contacts, SHIVAM can list up to 100 contacts using the Google People API with the read-only `contacts.readonly` scope. The Agent Manager panel displays each contact's available name, email addresses, phone numbers, and organization. The endpoint is `GET /v1/connectors/google_contacts/contacts`; it does not create, edit, or delete contacts. Automated tests mock the People API response; live listing requires the user's Google OAuth client configuration and explicit account consent.

## Google Maps address search

Google Maps accepts a manually entered API key. Enable the Geocoding API and configure billing for the Google Cloud project. After saving and testing the key, the Agent Manager panel can submit a user-entered address to `POST /v1/connectors/google_maps/geocode` with `{"address":"Sitabuldi, Nagpur"}`. The API returns the formatted address, latitude, longitude, place ID, and a Google Maps search link. Input is limited to 500 characters; the UI only performs a lookup after the user presses the search button. Automated tests mock Google responses; live lookups require the user's own API key, enabled API, and billing.

Google Maps also supports route planning and nearby place discovery with the same API key. Enable Directions API and Places API (Nearby Search) in the Google Cloud project and ensure billing is active. Use `POST /v1/connectors/google_maps/directions` with origin, destination and mode (driving, walking, bicycling or transit) to receive distance, duration, up to 20 route steps and a Google Maps directions link. Use `POST /v1/connectors/google_maps/places` with latitude, longitude, radius (maximum 50 km) and an optional allowlisted place type to retrieve up to 20 nearby results. Nearby search uses coordinates returned by the address lookup; SHIVAM does not request device location automatically. These requests incur Google Maps Platform usage and are tested with mocked responses only; live use requires the user's API key, enabled APIs and billing.

## Google Drive file actions

Google Drive uses the `drive.file` OAuth scope, which limits SHIVAM to files created by or explicitly opened/shared with the app; it does not grant unrestricted access to the entire Drive. In Agent Manager, search filenames and list up to 50 matching files, open a selected folder by its folder ID, and paginate results with `GET /v1/connectors/google_drive/files?query=notes&folder_id=FOLDER_ID&page_token=...`. Download a selected file with `GET /v1/connectors/google_drive/download?file_id=FILE_ID`; ordinary files are downloaded as-is and Google Docs/Sheets/Slides are exported as PDF. Downloads are capped at 8 MB. The app can still create a plain-text file with `POST /v1/connectors/google_drive/upload`; creation requires explicit user action. Automated tests mock Google APIs; live access requires the user's Google OAuth consent. To see existing files, open/share them with SHIVAM and reconnect if Google asks for new consent.


## Trello OAuth 1.0a

Configure `TRELLO_API_KEY`, `TRELLO_API_SECRET`, and the shared `SHIVAM_CONNECTOR_REDIRECT_BASE` on the SHIVAM API host. Register the exact callback URI `<SHIVAM_API_BASE>/v1/connectors/trello/oauth/callback` in the Trello Power-Up/API settings. SHIVAM obtains a short-lived request token, redirects the user to Trello for consent, validates the returned request token, and exchanges the verifier for an access token. Access-token values and token secrets are stored only in the protected local credentials file and are never returned by status/catalog responses. The connection check signs a read-only request for the authorized Trello member profile. OAuth tests mock Trello responses; live authorization requires the user's own Trello API key/secret and explicit consent.


## Google Photos Picker

Google Photos uses the official Photos Picker API with the read-only `photospicker.mediaitems.readonly` scope. In Agent Manager, start a selection session, open the returned Google Photos link in a separate tab (the Picker URI cannot be embedded in an iframe), choose media, and press Done. Then use the status check to confirm `mediaItemsSet` (respecting Google's returned `pollInterval` and `timeoutIn`) and retrieve up to 100 selected media metadata entries. The API supports explicit session deletion after use.

Routes: `POST /v1/connectors/google_photos/session`, `GET /v1/connectors/google_photos/session?session_id=...`, `GET /v1/connectors/google_photos/media_items?session_id=...&page_size=100`, and `DELETE /v1/connectors/google_photos/session?session_id=...`. Only user-selected media are listed; SHIVAM does not scan the Google Photos library. The UI displays file metadata only and does not download or upload photo bytes. Picker session `baseUrl` values are short-lived and should not be treated as permanent links.

Enable the Google Photos Picker API in the Google Cloud project and authorize the Google account. Automated tests mock the Picker API; live session creation and selection require the user's Google OAuth setup, consent, and an active Google Photos account.

## Google Tasks actions

Google Tasks uses the Google OAuth `tasks` scope. After authorizing Google Tasks, SHIVAM can list up to 100 tasks from the default task list using `GET /v1/connectors/google_tasks/tasks` and create a task using `POST /v1/connectors/google_tasks/tasks` with `{"title":"Pay electricity bill","notes":"Before Friday","due":"2026-12-20T23:59:00+05:30"}`. Task creation is initiated only by the user in the Agent Manager panel. Due dates must include a timezone and are normalized to UTC. Automated tests mock Google Tasks; live listing/creation requires Google OAuth client configuration and explicit account consent.


## YouTube read-only channel and uploads

YouTube uses the Google OAuth `youtube.readonly` scope. After authorizing the Google account, the Agent Manager > Personal service connectors panel can read the account's own channel metadata and list up to 25 recent items from its uploads playlist. Routes are `GET /v1/connectors/youtube/channel` and `GET /v1/connectors/youtube/videos?max_results=25`; the video route supports a Google API page token for pagination. Video links open on YouTube. This adapter does not upload, publish, edit, or delete videos. Enable YouTube Data API v3 in the Google Cloud project and grant explicit OAuth consent. Automated tests mock the provider API; live account access has not been verified without the user's Google OAuth setup and consent.



## Asana task actions

After authorizing Asana, SHIVAM can list up to 100 incomplete tasks assigned to the signed-in user in the first workspace returned by Asana, using GET /v1/connectors/asana/tasks?max_results=50. The Agent Manager panel can create a task with POST /v1/connectors/asana/tasks and JSON {title: Call bank, notes: Ask about the account, due_on: 2026-12-20}. The due date is optional and must use YYYY-MM-DD. Task creation requires explicit confirmation in the app. Automated tests mock Asana API responses; live listing and creation require the user's Asana OAuth app configuration, authorization, and workspace access.

## Dropbox file actions

Dropbox uses OAuth 2.0 with the minimum scopes `account_info.read`, `files.metadata.read`, and `files.content.write`. In Agent Manager, users can list up to 100 entries from the Dropbox root with `GET /v1/connectors/dropbox/files?max_results=50` and upload a plain UTF-8 text file with `POST /v1/connectors/dropbox/upload` and JSON `{"name":"notes.txt","content":"Notes"}`. Upload requires an explicit confirmation in the UI; names are restricted to a single root-level filename and content is limited to 1 MB. Listing returns metadata only (including a pagination cursor); it does not download file contents. Automated tests mock Dropbox API responses. Live access requires the user's Dropbox OAuth app configuration and explicit consent.

## Microsoft OneDrive file actions

After authorizing OneDrive, SHIVAM can list up to 50 root items with `GET /v1/connectors/microsoft_onedrive/files?max_results=50`. The response contains name, item ID, size, folder/file type, MIME type, last-modified time, and the provider web URL. The app can upload a plain UTF-8 text file to the OneDrive root with `POST /v1/connectors/microsoft_onedrive/upload` and JSON `{"name":"notes.txt","content":"Notes" }`. Upload requires explicit confirmation in the UI; file names are path-validated and content is limited to 1 MB. The OAuth grant uses `User.Read` and `Files.ReadWrite`. Automated tests mock Microsoft Graph; live access requires the user's Microsoft OAuth app configuration and explicit consent. Binary uploads, folder navigation, move, rename, and delete are not included.

## Microsoft Outlook read-only inbox

After authorizing Microsoft Outlook, SHIVAM can retrieve up to 25 recent Inbox message metadata entries using Microsoft Graph `GET /v1/connectors/microsoft_outlook/messages?max_results=25`. The response includes sender, subject, received time, read/unread status, attachment indicator, short provider-generated body preview, and Outlook web link. The adapter does not retrieve full message bodies, mark messages read, send, move, or delete mail. The Microsoft OAuth grant requests only User.Read and Mail.Read for this read-only inbox feature. Provider responses are mocked in automated tests; live access requires the user's Microsoft OAuth app configuration and explicit consent.

The current Agent Manager view displays the first 25 newest Inbox entries; the API also returns Graph's next-page link for a future explicit pagination control. The view does not fetch or expose full email content.


## Spotify read-only playlists

After authorizing Spotify, SHIVAM can list up to 50 of the signed-in user's playlists using `GET /v1/connectors/spotify/playlists?limit=50`. The Agent Manager panel displays playlist name, owner, track count, visibility, description, and Spotify link. This adapter is read-only: it does not start playback, change devices, or create/edit/delete playlists. The OAuth grant requests only `user-read-private`, `user-read-email`, and `playlist-read-private`; if Spotify was previously authorized with the broader connector scopes, disconnect and authorize again to grant the reduced scope set. Automated tests mock Spotify responses; live access requires the user's Spotify OAuth app configuration and explicit consent.


## Jira read-only issue access

After authorizing Jira, SHIVAM discovers the user's accessible Jira Cloud site and lists up to 50 recent issues assigned to the signed-in user using `GET /v1/connectors/jira/issues?max_results=50`. The Agent Manager panel displays issue key, summary, project, status, priority, due date, and update date, with a link to open the issue in Jira. The adapter requests only `read:me`, `read:jira-work`, and `offline_access`; it does not create, edit, transition, or delete issues. Automated tests mock Atlassian OAuth resources and Jira responses. Live access requires the user's Atlassian OAuth app credentials, Jira Cloud site access, and explicit consent.


## Linear read-only issues

- Linear uses the OAuth `read` scope only. If an older authorization granted broader scopes, disconnect and re-authorize to apply the reduced grant.
- `GET /v1/connectors/linear/issues?max_results=50` returns up to 50 issues assigned to the authorized user, including identifier, title, team, project, workflow state, priority, due date, update time, and issue URL. The response includes a next-page cursor when Linear reports more issues; the current UI shows the first page only.
- The connector is read-only: SHIVAM does not create, edit, assign, comment on, or close Linear issues.
- Provider-mocked CI covers GraphQL requests and error handling. Live Linear OAuth requires the user's Linear OAuth app credentials and consent and is not verified by CI.


## Notion pages (read-only)

The Notion panel searches the first bounded page (up to 100 results) of pages visible to the authorized Notion integration. It does not yet expose subsequent cursor pages. Share the required pages with the integration in Notion; OAuth authorization alone does not grant access to every workspace page. The API returns validated page title, URL, parent type, and timestamps only. It does not read page block contents or create, edit, archive, or delete pages. Malformed provider responses and network failures return safe errors without exposing credentials. Endpoint: `GET /v1/connectors/notion/pages?max_results=50&query=...`. Configure `NOTION_CLIENT_ID` and `NOTION_CLIENT_SECRET`; live OAuth and workspace access require user authorization.
## Evernote archive import (local, read-only)
- Export notes from Evernote as an ENEX archive, then choose that file in SHIVAM Agents > Personal service connectors.
- SHIVAM imports note titles, plain-text content, tags, and timestamps into its local evernote_notes.json index. Re-importing a note with the same Evernote GUID updates that entry rather than duplicating it.
- The importer accepts files up to 5 MB and indexes up to 500 notes per archive; note content is capped at 100,000 characters per note.
- This is a user-driven ENEX export/import workflow, not a live Evernote OAuth connection. It does not read or modify the Evernote account and does not sync future changes automatically. The local index file uses restrictive 0600 permissions where supported.



## Todoist read-only task listing

Todoist uses a personal API token entered by the user in SHIVAM and stored in the protected local credentials file. `GET /v1/connectors/todoist/tasks?max_results=50&query=...` lists and locally filters task titles. The adapter validates the provider response, handles network/JSON failures, follows cursor pagination while searching, and scans at most ten provider pages per request. It returns at most 100 tasks and reports `has_more` when the scan limit leaves additional pages. Task links are exposed only for HTTPS URLs on `todoist.com` or `app.todoist.com`. This connector is read-only; it does not create, complete, edit, or delete tasks. Automated tests mock provider responses; live account verification requires the user's own Todoist token and explicit setup in SHIVAM.

## Trello boards and cards (read-only)

After authorizing Trello, SHIVAM can list up to 50 open boards with `GET /v1/connectors/trello/boards?max_results=50&query=...`, then list up to 100 cards from a selected board with `GET /v1/connectors/trello/cards?board_id=...&max_results=100&query=...`. Results include board/card names, descriptions, due dates, and Trello links. The connector uses signed OAuth 1.0a requests and read-only authorization. It does not create, edit, move, archive, or delete boards or cards. Automated tests mock Trello responses; live access requires the user's Trello API key/secret, OAuth authorization, and board membership.

## Zapier Webhooks (explicit event trigger)
- In Zapier, create a Zap using **Webhooks by Zapier → Catch Hook**, then copy its HTTPS Catch Hook URL into SHIVAM > Agents > Personal service connectors > Zapier Webhooks.
- SHIVAM can send an explicitly confirmed event with a small JSON data object to that hook. The endpoint is `POST /v1/connectors/zapier/trigger`.
- The connector accepts only HTTPS URLs on the exact `hooks.zapier.com` host and the Catch Hook path format; redirects are disabled to reduce SSRF risk. Event payloads are limited to 20 fields and 12 KB.
- This is outbound trigger-only integration. It does not browse or control Zapier workflows, read Zap history, or automatically trigger events without an explicit SHIVAM action. Zapier plan limits and task charges may apply. Live delivery requires the user's Zapier account and Catch Hook URL.

## GitHub
- Authorize GitHub in SHIVAM using the configured GitHub OAuth app. The existing connector uses the `repo` and `read:user` scopes; private repositories are visible only when the authorized account has access.
- In Agents > Personal service connectors > GitHub, list up to 100 repositories, then enter a repository as `owner/name` to view up to 30 open Issues, up to 30 Pull Requests, or the latest 20 GitHub Actions workflow runs.
- SHIVAM can create a GitHub Issue with a title and optional description. The UI asks for confirmation before submitting it.
- Routes: `GET /v1/connectors/github/repositories`, `GET /v1/connectors/github/issues?repository=owner/name&state=open`, `POST /v1/connectors/github/issues`, `GET /v1/connectors/github/pulls?repository=owner/name&state=open`, and `GET /v1/connectors/github/runs?repository=owner/name`.
- This adapter does not edit source files, create branches or pull requests, merge PRs, modify repository settings, or dispatch workflows. Workflow runs are read-only. API responses are bounded and only selected metadata is returned.
- Automated tests mock GitHub API responses. Live OAuth, private repository access, issue creation, and Actions visibility require the user's GitHub OAuth app configuration and explicit account consent; they have not been verified by CI.

## Google Sheets
- Authorize the Google account through SHIVAM's Google OAuth flow with the `https://www.googleapis.com/auth/spreadsheets` scope.
- In Agents > Personal service connectors > Google Sheets, paste the spreadsheet ID (the long value between `/d/` and `/edit` in the Sheet URL) and a range such as `Sheet1!A1:D20`.
- SHIVAM can read up to 100 rows and 20 columns from the specified range. To add data, enter comma-separated cell values and confirm; SHIVAM appends one row to the specified range.
- The API routes are `GET /v1/connectors/google_sheets/values` and `POST /v1/connectors/google_sheets/append`. The connector only accesses the spreadsheet ID and range explicitly supplied by the user; it does not enumerate the user's Drive files or create or delete spreadsheets.
- Automated tests mock Google responses. Live Google OAuth and spreadsheet access require the user's own Google Workspace account, consent and a spreadsheet shared with that account.

## Home Assistant TV controls
Configure the Home Assistant instance URL and a long-lived access token in SHIVAM. The TV must first be added to Home Assistant through a supported integration. SHIVAM lists only `media_player` entities and offers power, play/pause, volume, and source selection. Every TV command requires a separate confirmation dialog before it is sent. TV capabilities vary by model and Home Assistant integration; the connector does not bypass network isolation or control unsupported devices.

