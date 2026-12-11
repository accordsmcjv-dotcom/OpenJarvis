# Personal Knowledge Base

Personal Knowledge Base is an independently maintained, user-curated feature. It stores only items explicitly submitted by the user; it does not automatically ingest chat history or data from other feature stores.

## Boundaries

- Dedicated UI panel: `frontend/src/pages/PersonalKnowledgeBasePanel.tsx`, mounted in Memory & Learning.
- Dedicated frontend API client: `frontend/src/lib/personal-knowledge-base.ts`.
- Dedicated implementation: `openjarvis.tools.personal_knowledge_base`
- Dedicated SQLite database: `personal_knowledge_base.db`
- Dedicated API router: `openjarvis.server.personal_knowledge_base_routes`
- API prefix: `/v1/personal-knowledge-base`
- Feature-specific tests: `tests/server/test_personal_knowledge_base_routes.py` and `tests/learning/test_personal_knowledge_base_store.py`

## API

- `GET /` — list saved items (limit 1–200)
- `GET /search?q=...` — search title, content, source and tags
- `POST /` — create an item; provide `item_id` to update
- `DELETE /{item_id}` — delete an item

Items contain title, content, optional source and tags, and created/updated timestamps. Input sizes and list limits are validated. Unknown update/delete IDs return 404.

## Privacy and persistence

Only explicit create/update requests write content. Data remains in this feature's own SQLite file; it is not copied into Adaptive Learning, Learning Log, Trace History, or other feature databases. Search is local over stored entries and returns ranked matches.

## Validation

Run the Personal Knowledge Base route and store tests along with the repository's full CI. This documentation does not imply a mobile-device test.
