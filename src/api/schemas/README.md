# src/api/schemas

[#src-api-schemas](#src-api-schemas)

## What's here

- `auth.py` — `RegisterRequest`, `LoginRequest`, `AuthResponse`.
- `runs.py` — `StartRunRequest`, `RunStatusResponse`, `PendingReview`, `ResumeRequest`, `RunSummary`, `RunListResponse`.
- `audit.py` — `AuditEvent`, `AuditLogResponse`.

## Conventions

- One file per router's concern, matching the POC tier's split (which the POC tier keeps in one file at its smaller scale — this tier has enough surface area, plus auth and audit, to warrant separating them).
- `RunSummary` (used in the list endpoint) is intentionally lightweight — it doesn't include `context` or `audit_trail`, since listing runs shouldn't require loading full graph state for each one. Use `GET /runs/{id}` for full detail on a specific run.
