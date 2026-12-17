# SHIVAM service connectors

The Agent Manager > Messaging Channels panel includes account authorization for the following services:

- Google: Gmail, Calendar, Meet (Calendar events), Drive, Contacts, Tasks, Photos Picker, YouTube, and Maps API key.
- Microsoft: Outlook (mail/calendar) and OneDrive.
- Slack, Discord, Notion, GitHub, and Zoom.
- Home Assistant and WhatsApp Cloud API.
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

Register the exact callback URI shown by the app/API host for each provider:
`<SHIVAM_API_BASE>/v1/connectors/<connector_id>/oauth/callback`

OAuth uses a random state and PKCE verifier with a ten-minute state lifetime. Providers may require their own app review, verification, organization admin approval, or publishing before personal accounts can authorize.

## Manual credentials

- Google Maps: API key with the required Maps/Geocoding API enabled and billing configured.
- Home Assistant: instance base URL and a long-lived access token.
- WhatsApp Cloud API: Meta access token and WhatsApp Phone Number ID.

Enter credentials only in the SHIVAM app. The API stores them in the local credentials file with restrictive OS file permissions (0600 where supported); status and catalog endpoints never return secret values. This is file-permission protection, not encryption at rest. Protect the device and its app data accordingly.

## Current implementation boundary

This change provides the connector catalog, OAuth/API-key setup, local credential storage, disconnect, and provider connection checks. It does not yet claim every provider's full business actions (for example sending mail, editing calendar events, uploading files, or sending WhatsApp messages) are implemented. Each provider action needs its own permission-reviewed API adapter and integration tests. Live account verification requires the user's own provider credentials and consent; no real secrets are needed in GitHub CI.
