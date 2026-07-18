"""End-to-end tests through the actual FastAPI app: register/login, run ownership
isolation between users, and the full start -> pause -> resume -> completed lifecycle,
plus the audit log and run-list endpoints.
"""

from unittest.mock import patch

supervisor_calls = {"n": 0}


def _fake_generate_structured(system_prompt: str, user_prompt: str) -> dict:
    if "Supervisor" in system_prompt:
        supervisor_calls["n"] += 1
        if supervisor_calls["n"] == 1:
            return {"next_agent": "research", "rationale": "r1", "agent_input": {}}
        return {"next_agent": "STOP", "rationale": "done", "agent_input": {}}
    elif "Summarizer" in system_prompt:
        return {"final_summary": "E2E summary."}
    return {"summary": "e2e work", "structured_output": {"x": 1}, "warnings": []}


def _register_and_login(client, email: str) -> str:
    r = client.post("/auth/register", json={"email": email, "password": "a-real-password-123"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_full_lifecycle_auth_and_ownership():
    supervisor_calls["n"] = 0
    with (
        patch("api.orchestrator.agents.base.generate_structured", side_effect=_fake_generate_structured),
        patch("api.orchestrator.agents.supervisor.generate_structured", side_effect=_fake_generate_structured),
        patch("api.orchestrator.agents.summarizer.generate_structured", side_effect=_fake_generate_structured),
    ):
        from fastapi.testclient import TestClient

        from app import app

        with TestClient(app) as client:  # triggers the lifespan handler (opens the checkpointer)
            assert client.get("/ping").status_code == 200

            token_a = _register_and_login(client, "alice@example.com")
            token_b = _register_and_login(client, "bob@example.com")
            headers_a = {"Authorization": f"Bearer {token_a}"}
            headers_b = {"Authorization": f"Bearer {token_b}"}

            # Duplicate registration should fail.
            r = client.post("/auth/register", json={"email": "alice@example.com", "password": "whatever123"})
            assert r.status_code == 409, r.text

            # Alice starts a run that pauses for review.
            r = client.post(
                "/runs",
                json={"user_request": "Evaluate X", "review_agents": ["research"]},
                headers=headers_a,
            )
            assert r.status_code == 200, r.text
            data = r.json()
            assert data["status"] == "paused"
            run_id = data["run_id"]

            # Bob must NOT be able to see or resume Alice's run.
            assert client.get(f"/runs/{run_id}", headers=headers_b).status_code == 404
            r = client.post(f"/runs/{run_id}/resume", json={"action": "approve"}, headers=headers_b)
            assert r.status_code == 404

            # Alice can see and resume her own run.
            assert client.get(f"/runs/{run_id}", headers=headers_a).status_code == 200

            r = client.post(f"/runs/{run_id}/resume", json={"action": "approve"}, headers=headers_a)
            assert r.status_code == 200, r.text
            data = r.json()
            assert data["status"] == "completed"
            assert data["final_summary"] == "E2E summary."

            # Alice's run list includes it; Bob's doesn't.
            r = client.get("/runs", headers=headers_a)
            assert r.status_code == 200
            assert any(run["run_id"] == run_id for run in r.json()["runs"])

            r = client.get("/runs", headers=headers_b)
            assert r.status_code == 200
            assert not any(run["run_id"] == run_id for run in r.json()["runs"])

            # Alice's audit log has entries for her actions.
            r = client.get("/audit", headers=headers_a)
            assert r.status_code == 200
            event_types = {e["event_type"] for e in r.json()["events"]}
            assert "REGISTER" in event_types
            assert "RUN_STARTED" in event_types
            assert "RUN_COMPLETED" in event_types

            # No token at all -> 401.
            assert client.get("/runs").status_code == 401


def test_unauthenticated_request_rejected():
    from fastapi.testclient import TestClient

    from app import app

    with TestClient(app) as client:
        r = client.post("/runs", json={"user_request": "test"})
        assert r.status_code == 401
        assert r.json()["error_code"] == "UNAUTHORIZED"
