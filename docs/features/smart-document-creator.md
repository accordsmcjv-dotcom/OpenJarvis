# Smart Documents

Smart Documents provides an isolated, local SQLite workspace for creating and managing user-authored documents.

## Included

- Blank, letter, report, proposal, meeting notes, and project plan templates.
- Create, list, search, retrieve, edit, and delete saved drafts.
- Markdown and plain-text downloads.
- DOCX export using a standard-library Open XML package writer; Unicode text is preserved.
- PDF output through the browser's print dialog. Choose **Save as PDF** in the print destination. This path depends on the browser or Android WebView print support.
- Optional AI first drafts through the Gemini OpenAI-compatible endpoint.

## AI drafting setup

Set `GEMINI_API_KEY` in the SHIVAM server environment. Optionally set `GEMINI_MODEL`; the default is `gemini-2.5-flash`.

The API does not save generated text automatically. It returns an editable draft to the UI; the user must review and explicitly save it. If no key is configured, the generate endpoint returns HTTP 503 with setup guidance. Provider credentials are never returned to the client.

## API

- `GET /v1/document-creator/templates`
- `GET /v1/document-creator/documents`
- `POST /v1/document-creator/documents`
- `POST /v1/document-creator/generate`
- `GET /v1/document-creator/documents/{document_id}`
- `PUT /v1/document-creator/documents/{document_id}`
- `DELETE /v1/document-creator/documents/{document_id}`
- `GET /v1/document-creator/documents/{document_id}/export`
- `GET /v1/document-creator/documents/{document_id}/export/docx`

## Privacy and limits

Drafts are stored in the dedicated `smart_document_creator.sqlite3` database (override with `OPENJARVIS_DOCUMENT_CREATOR_DB`). No chat history is scraped, and there is no automatic email, upload, or sharing. AI drafting sends only the document title, chosen template sections, and the instructions explicitly entered by the user to Gemini. Review generated facts before saving or using a document.

## Verification

The dedicated workflow runs focused backend tests (including DOCX archive validation and a mocked Gemini response), Ruff checks, and frontend production build. Live Gemini credentials and physical Android print/download behavior require separate runtime validation.
