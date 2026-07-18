# Usage

[#usage](#usage)

## 1. Register

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "a-real-password"}'
```

```json
{ "access_token": "eyJ...", "token_type": "bearer", "user_id": "user-3f9c1e2b4a7d" }
```

Save `access_token` — every request below needs it as `Authorization: Bearer <token>`.

## 2. Start a run

```bash
curl -X POST http://localhost:8000/runs \
  -H "Authorization: Bearer eyJ..." \
  -H "Content-Type: application/json" \
  -d '{
    "user_request": "Evaluate whether we should proceed with this vendor proposal.",
    "review_agents": ["recommendation"]
  }'
```

```json
{
  "run_id": "run-8a2b1c3d4e5f",
  "status": "paused",
  "executed_agents": ["research", "analysis"],
  "context": { "...": "..." },
  "pending_review": {
    "agent": "recommendation",
    "output": {"summary": "...", "structured_output": {"decision": "proceed"}, "warnings": []}
  },
  "audit_trail": [ "..." ]
}
```

## 3. Resume it

```bash
curl -X POST http://localhost:8000/runs/run-8a2b1c3d4e5f/resume \
  -H "Authorization: Bearer eyJ..." \
  -H "Content-Type: application/json" \
  -d '{"action": "approve"}'
```

## 4. List your runs

```bash
curl http://localhost:8000/runs -H "Authorization: Bearer eyJ..."
```

```json
{
  "runs": [
    {"run_id": "run-8a2b1c3d4e5f", "user_request": "Evaluate whether we should proceed...", "created_at": "2026-07-18T09:00:00+00:00"}
  ]
}
```

## 5. Check your audit log

```bash
curl http://localhost:8000/audit -H "Authorization: Bearer eyJ..."
```

```json
{
  "events": [
    {"id": "audit-...", "user_id": "user-3f9c1e2b4a7d", "run_id": "run-8a2b1c3d4e5f", "event_type": "RUN_COMPLETED", "description": "Run completed", "timestamp": "2026-07-18T09:05:00+00:00"},
    {"id": "audit-...", "user_id": "user-3f9c1e2b4a7d", "run_id": "run-8a2b1c3d4e5f", "event_type": "RUN_RESUMED", "description": "action=approve", "timestamp": "2026-07-18T09:04:30+00:00"},
    {"id": "audit-...", "user_id": "user-3f9c1e2b4a7d", "run_id": "run-8a2b1c3d4e5f", "event_type": "RUN_STARTED", "description": "Evaluate whether we should proceed...", "timestamp": "2026-07-18T09:00:00+00:00"}
  ]
}
```

## What happens if you try to access someone else's run

```json
{
  "error_code": "RUN_NOT_FOUND",
  "message": "No run found: run-8a2b1c3d4e5f",
  "details": null
}
```

This is deliberate — a run belonging to another user returns the same 404 as a run that doesn't exist at all, rather than a 403 that would confirm the run_id is valid.

## Log back in later

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "a-real-password"}'
```

Tokens expire after `JWT_EXPIRY_MINUTES` (default 480 = 8 hours).
