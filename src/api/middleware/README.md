# src/api/middleware

[#src-api-middleware](#src-api-middleware)

## What's here

- `auth_middleware.py` — JWT (HS256) verification. Checks every request except `/ping`, docs routes, and `/auth/register`/`/auth/login`. On success, attaches `request.state.user_id`.

## Conventions

- This is single-mode auth (local JWT only) — no SSO. If you need SSO, that's the advanced tiers.
- `request.state.user_id` is the only thing routers should trust for identity — don't accept a `user_id` from a request body or query param as an alternative source of truth.
- Combined with `routers/runs.py`'s `_require_ownership()` check, this is what makes run isolation between users actually enforced, not just a convention — see `tests/test_api_e2e.py` for a test that verifies one user genuinely cannot access another's run.
