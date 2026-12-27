# SHIVAM expanded connectors

This feature set uses the Main `ConnectorRegistry`, `KnowledgeStore`, OAuth flow and `ToolExecutor`. It does not use the legacy `service_connectors.py` implementation.

## Read-only sources

- **Asana:** connect with a personal access token from Asana Developer Console. Sync reads workspaces and tasks assigned to the current user.
- **GitLab:** connect with a GitLab.com personal access token with `read_api` scope. Sync reads member projects, assigned issues and merge requests.
- **Linear:** connect with a Linear API key. Sync reads issues assigned to the current user.
- **Jira Cloud:** supply the account email, API token and HTTPS site host (for example `company.atlassian.net`). The connector rejects non-HTTPS, non-Atlassian hosts and validates the account before saving credentials. Sync reads issues assigned to the current user.
- **Spotify:** reconnect after granting `user-read-recently-played`, `playlist-read-private` and `playlist-read-collaborative`. Sync indexes recent tracks and playlist metadata.
- **Dropbox:** configure a Dropbox app client ID and secret, then complete the OAuth browser flow. The authorization code is exchanged for access and refresh tokens; it is never stored as a bearer token.

## Explicitly confirmed write actions

The following actions set `ToolSpec.requires_confirmation=True` and must pass Main's capability policy before they can execute:

- Create an Asana task.
- Upload a small text/Markdown/CSV/JSON file to Dropbox.
- Create a GitHub issue.
- Append Google Sheets rows.
- Upload a text file to OneDrive.
- Trigger a Zapier Catch Hook.
- Control a Home Assistant TV.

A denied capability cannot be overridden by approving the action. Credentials are read from the connector's dedicated credential store and are not included in user-visible summaries.

## Setup notes

- Google Keep requires a Google Workspace account with Keep API access and OAuth consent; a consumer Google account may not be eligible.
- Provider account setup and OAuth/PAT consent are external prerequisites. CI uses mocked provider responses and does not claim a live account connection.
- Real account tests require the user's own credentials. Do not commit tokens, API keys, client secrets or sample account data.
- No APK is built by this feature.
