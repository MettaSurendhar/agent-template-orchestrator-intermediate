# src/api/routers

[#src-api-routers](#src-api-routers)

## What's here

| File | Endpoints | Purpose |
| --- | --- | --- |
| `auth.py` | `POST /auth/register`, `POST /auth/login` | Account creation and login, issuing a JWT |
| `runs.py` | `POST /runs`, `GET /runs`, `GET /runs/{id}`, `POST /runs/{id}/resume` | Start/list/inspect/resume orchestration runs, scoped to the authenticated user |
| `audit.py` | `GET /audit` | The current user's recent audit events |

## Conventions

- Every endpoint (except `auth.py`'s own) reads `request.state.user_id`, set by `auth_middleware.py` — never re-derive or trust a user ID from the request body.
- `runs.py`'s `_require_ownership(run_id, user_id)` gates `GET /runs/{id}` and `POST /runs/{id}/resume` — it raises a 404 (not 403) for a run that exists but belongs to someone else, so an unauthorized caller can't even confirm the run_id is valid.
- The compiled graph lives on `request.app.state.graph` (set once in `app.py`'s lifespan handler) — routers read it from there, they don't import a module-level singleton like the POC tier does. This is because the checkpointer's DB connection has its own async lifecycle tied to app startup/shutdown.
- Raise `APIException` on failure; never let a raw exception escape.
