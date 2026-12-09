# Learning Log

Learning Log is an independently addressable SHIVAM feature for recording concise
learning-cycle outcomes. It has its own SQLite database
(`learning_log.db`), store module (`openjarvis.learning.learning_log`),
HTTP route (`GET /v1/learning/log`), frontend API client, and UI panel.

## Data and privacy

The store records status, a generated summary, timestamp, and structured outcome
details. It filters the `training_data`, `examples`, `raw_traces`, and
`messages` fields before persistence. It does not store raw conversations or
training payloads.

## API

- `GET /v1/learning/log?limit=50`
- `limit` must be between 1 and 200.
- Response: `{ "runs": [...], "count": 0 }`

The endpoint is read-only. Learning-cycle producers can append outcomes through
`LearningLogStore.record()`; the UI can refresh and display recent records.

## Verification

The store tests cover persistence across reopen, filtered sensitive payload fields,
input validation, result ordering, and the bounded list limit. Route tests cover
the HTTP contract and invalid query limits.
