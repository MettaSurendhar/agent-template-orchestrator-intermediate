# src/api/orchestrator

[#src-api-orchestrator](#src-api-orchestrator)

This is the template's core — everything that makes it an *orchestrator* rather than a single-agent RAG loop lives here.

## What's here

- **`state.py`** — `OrchestratorState`, the TypedDict every graph node reads/writes. `executed_agents` and `audit_trail` use `operator.add` reducers so nodes only return their own new entries. This tier adds a `user_id` field (absent at the POC tier) so agent nodes and audit entries can be attributed to whoever started the run.
- **`graph.py`** — `build_graph(checkpointer)`, which builds and compiles the `StateGraph` given an already-open checkpointer. Unlike the POC tier, this does **not** construct its own checkpointer or hold a module-level `compiled_graph` singleton — `AsyncSqliteSaver` has its own async lifecycle tied to an open DB connection, which `app.py`'s lifespan handler manages, storing the built graph on `app.state.graph`.
- **`run_utils.py`** — `build_status_response()`, which turns a LangGraph `StateSnapshot` into the API's `RunStatusResponse` shape, including detecting a pending review from `snapshot.tasks[*].interrupts`.
- **`agents/`** — see its own README. The Supervisor, Summarizer, and 5 example specialists — unchanged from the POC tier.

## Conventions

- **Never mutate `OrchestratorState` in place** — every node returns a dict of the fields it's updating, and LangGraph merges it into state (using each field's reducer, or last-write-wins for fields without one).
- `graph.py`'s `build_graph()` must be called exactly once per app process, inside the lifespan handler, with a checkpointer that's already open — calling it per-request would mean handing out a fresh (and differently-scoped) checkpointer connection on every call, which defeats the point of durable state.
- If you add a specialist, you only need to touch `agents/registry.py` (add the entry) — `graph.py` loops over `AGENT_REGISTRY` to add the node, wire it into the Supervisor's routing options, and add its loop-back edge, all dynamically.
