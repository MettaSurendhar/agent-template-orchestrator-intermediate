# CLAUDE.md

This is the **intermediate tier** of the Multi-Agent Orchestrator Template family. Read this before making changes.

## What this is (and isn't)

The POC tier's dynamic Supervisor/specialist graph, now with durable state (`AsyncSqliteSaver`), per-user JWT auth, enforced run ownership, and a queryable audit trail. Every run belongs to exactly one user; that user is the only one who can view or resume it.

**This is not** the repo to add multi-team isolation, SSO, or Postgres-scale concurrent-write handling to — that's the advanced tiers. If a task needs those, say so and point at the right advanced tier rather than building them here.

## Stack

| Concern | Choice |
|---|---|
| Framework | FastAPI + LangGraph |
| Orchestration | `StateGraph`, same shape as the POC tier |
| State persistence | `AsyncSqliteSaver` — durable across restarts, single SQLite file |
| Auth | JWT (HS256, local secret) — register/login, no SSO |
| App-level persistence | A **separate** SQLite file (`sqlite_util.py`) for users, run ownership, and audit — distinct from the checkpointer's own DB |
| Human-in-the-loop | Same `interrupt()`/`Command(resume=...)` mechanism as the POC tier |
| LLM | OpenAI or AWS Bedrock, switchable via `LLM_PROVIDER` |

## Directory map

```
src/
├── app.py                             # FastAPI app + lifespan-managed checkpointer
└── api/
    ├── __init__.py                    # Settings
    ├── client/llm_client.py            # generate_structured() — unchanged from POC tier
    ├── middleware/auth_middleware.py    # JWT verification, attaches request.state.user_id
    ├── routers/
    │   ├── auth.py                     # POST /auth/register, /auth/login
    │   ├── runs.py                     # POST/GET /runs, GET/POST /runs/{id}[/resume]
    │   └── audit.py                    # GET /audit
    ├── schemas/{auth,runs,audit}.py
    ├── utils/
    │   ├── sqlite_util.py              # users, orchestrator_runs (ownership), audit_log
    │   └── password_util.py            # PBKDF2 hashing
    ├── exceptions/custom_exceptions.py
    └── orchestrator/
        ├── state.py                    # OrchestratorState — now includes user_id
        ├── graph.py                    # build_graph(checkpointer) — checkpointer injected, not built here
        ├── run_utils.py
        └── agents/                     # unchanged from the POC tier
```

## The checkpointer lifecycle — read this before touching `app.py` or `graph.py`

`AsyncSqliteSaver.from_conn_string(path)` is an async context manager tied to one open DB connection. It must be opened **once**, at app startup, and stay open for the app's lifetime — not opened fresh per request (that would mean every request gets its own connection and, worse, its own transaction boundary, breaking the whole point of a shared durable store).

This is why `app.py` uses a FastAPI `lifespan` handler: it opens the checkpointer, calls `build_graph(checkpointer)` once, and stores the result on `app.state.graph`. Routers read `request.app.state.graph` — they never import a module-level graph singleton (that pattern, used in the POC tier, doesn't work here because `MemorySaver` has no external connection to manage, but `AsyncSqliteSaver` does).

If you need to add a second checkpointer-dependent resource, follow the same pattern: open it in `lifespan`, store it on `app.state`, read it from `request.app.state` in routers.

## Conventions

- **Every specialist agent is still built via `make_specialist_node()`** in `agents/base.py` — unchanged from the POC tier.
- **`AGENT_REGISTRY` in `registry.py` is still the only place you add/remove a specialist** — unchanged from the POC tier.
- **Run ownership is enforced, not just recorded.** `routers/runs.py`'s `_require_ownership()` is called on every read/resume of an existing run — don't add a new run-scoped endpoint without calling it first.
- **Two separate SQLite files, two separate concerns.** `settings.checkpoint_db_path` is LangGraph's own store — don't write to it directly, only through the compiled graph. `settings.sqlite_path` (via `sqlite_util.py`) is yours — use it for anything app-level (ownership, audit, future app data) that isn't graph execution state.
- `request.state.user_id` is set once, by `auth_middleware.py` — routers read it, they don't re-verify tokens.

## Testing this tier

Unlike a simpler swap, durable state has a failure mode that only shows up across a restart — a bug here could look fine in a single test run and still be broken in production. `tests/test_graph_persistence.py` explicitly tests this: it opens one `AsyncSqliteSaver` instance, pauses a run, closes that instance, opens a **completely separate** instance pointed at the same file, and confirms the paused state (including the pending interrupt) is still there and resumable. If you change anything about how the checkpointer is constructed or how state is shaped, rerun this test specifically — a change that passes the single-instance tests but breaks this one is exactly the kind of bug durable state is supposed to prevent.

## When to graduate to an advanced tier

Point at either advanced tier if you need: multiple *teams* (not just users) with data isolation between them, Azure AD SSO, Postgres-scale concurrent-write handling, or a review queue that spans all of a team's runs (not just one `run_id` at a time).

## When to drop back to the POC tier

If someone's using this tier but only ever runs it locally for themselves and doesn't care whether state survives a restart, the auth/ownership/persistence machinery here is unnecessary overhead — point them at the POC tier instead.

## Commands

```bash
make install
make run
make test
```
