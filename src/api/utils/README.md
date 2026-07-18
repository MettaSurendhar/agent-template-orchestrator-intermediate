# src/api/utils

[#src-api-utils](#src-api-utils)

## What's here

- **`sqlite_util.py`** — users, run ownership (`orchestrator_runs`), and the audit log. This is a **separate SQLite file** from LangGraph's own checkpoint store (`settings.checkpoint_db_path`, managed entirely by `AsyncSqliteSaver` in `orchestrator/graph.py` + `app.py`) — this file holds application-level concerns (who owns which run, what happened when), not graph execution state.
- **`password_util.py`** — PBKDF2-HMAC password hashing (stdlib only).

## Conventions

- Keep these two persistence layers separate. It's tempting to store run ownership as part of the graph state itself (in `OrchestratorState`), but keeping it in `sqlite_util.py` instead means you could swap the checkpointer (e.g. to Postgres in the advanced tier) without touching how ownership/audit work, and vice versa.
- If `sqlite_util.py` starts feeling like it's doing too much as your schema grows (more tables, more relationships), that's a signal you're ready for the advanced tier's Postgres-backed persistence, not a signal to split this file further.
