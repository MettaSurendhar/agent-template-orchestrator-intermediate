# Contributing

[#contributing](#contributing)

Before adding something, ask: *"Does this need per-user scoping I'd have to retrofit everywhere, or does it actually need team-level isolation (which means it belongs in an advanced tier)?"*

Good contributions: bug fixes, improvements to the ownership-check logic, a clearer audit event type, a test that exercises another restart/persistence edge case.

Belongs in an advanced tier instead: team/org-level isolation, SSO, Postgres migration, a cross-run review queue.

## Setup

```bash
make install
```

## Making a change

1. Branch from `main`.
2. If touching `app.py`'s lifespan handler or `graph.py`'s checkpointer wiring, rerun `tests/test_graph_persistence.py` specifically — this is the one test that catches bugs that only manifest across a simulated restart.
3. Run `make test` before opening a PR. The tests mock the LLM, so no API key is needed.

## Reporting bugs

Include whether the issue reproduces immediately or only after a restart — that distinction usually points straight at whether the bug is in the graph logic or the checkpointer lifecycle.
