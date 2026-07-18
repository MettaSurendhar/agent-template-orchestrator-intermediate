import uuid

from fastapi import APIRouter, Request
from langgraph.types import Command

from api.exceptions.custom_exceptions import APIException, ErrorCode
from api.orchestrator.run_utils import build_status_response
from api.orchestrator.state import OrchestratorState
from api.schemas.runs import ResumeRequest, RunListResponse, RunStatusResponse, RunSummary, StartRunRequest
from api.utils import sqlite_util

router = APIRouter(prefix="/runs", tags=["Runs"])


def _config(run_id: str) -> dict:
    return {"configurable": {"thread_id": run_id}}


def _require_ownership(run_id: str, user_id: str) -> None:
    """Raise RUN_NOT_FOUND (not 403) if the run doesn't exist or belongs to someone else.

    Returning 404 rather than 403 for a cross-user access attempt avoids confirming
    to an unauthorized caller that a given run_id even exists.
    """
    owner = sqlite_util.get_run_owner(run_id)
    if owner is None or owner != user_id:
        raise APIException(status_code=404, error_code=ErrorCode.RUN_NOT_FOUND, message=f"No run found: {run_id}")


@router.post("", response_model=RunStatusResponse)
async def start_run(request: Request, body: StartRunRequest):
    """Start a new orchestration run, owned by the authenticated user."""
    user_id = request.state.user_id
    run_id = f"run-{uuid.uuid4().hex[:12]}"
    graph = request.app.state.graph

    initial_state: OrchestratorState = {
        "run_id": run_id,
        "user_id": user_id,
        "user_request": body.user_request,
        "artifacts": body.artifacts,
        "review_agents": body.review_agents,
        "context": {},
        "executed_agents": [],
        "audit_trail": [],
        "next_agent": "",
        "rationale": "",
        "agent_input": {},
        "status": "running",
        "final_summary": "",
    }

    sqlite_util.register_run(run_id, user_id, body.user_request)
    sqlite_util.log_event(user_id, run_id, "RUN_STARTED", body.user_request)

    try:
        await graph.ainvoke(initial_state, config=_config(run_id))
    except Exception as e:
        raise APIException(
            status_code=500,
            error_code=ErrorCode.GRAPH_EXECUTION_FAILED,
            message="The orchestration run failed.",
            details=str(e),
        ) from e

    snapshot = await graph.aget_state(_config(run_id))
    response = build_status_response(run_id, snapshot)

    if response.status == "completed":
        sqlite_util.log_event(user_id, run_id, "RUN_COMPLETED", "Run completed")

    return response


@router.get("", response_model=RunListResponse)
async def list_runs(request: Request):
    """List the authenticated user's runs."""
    user_id = request.state.user_id
    rows = sqlite_util.list_runs(user_id)
    return RunListResponse(
        runs=[RunSummary(run_id=r["run_id"], user_request=r["user_request"], created_at=r["created_at"]) for r in rows]
    )


@router.get("/{run_id}", response_model=RunStatusResponse)
async def get_run(request: Request, run_id: str):
    """Fetch the current status of a run you own."""
    user_id = request.state.user_id
    _require_ownership(run_id, user_id)

    graph = request.app.state.graph
    snapshot = await graph.aget_state(_config(run_id))
    return build_status_response(run_id, snapshot)


@router.post("/{run_id}/resume", response_model=RunStatusResponse)
async def resume_run(request: Request, run_id: str, body: ResumeRequest):
    """Resume a paused run you own, after human review.

    - action="approve": continue with the agent's original output unchanged.
    - action="edit": continue with `edited_output` in place of the agent's original output.
    - action="reject": stop the run at this stage (status becomes "rejected").
    """
    user_id = request.state.user_id
    _require_ownership(run_id, user_id)

    graph = request.app.state.graph
    snapshot = await graph.aget_state(_config(run_id))

    if not snapshot.next:
        raise APIException(
            status_code=409, error_code=ErrorCode.RUN_NOT_PAUSED, message=f"Run {run_id} is not awaiting review."
        )

    if body.action == "edit" and body.edited_output is None:
        raise APIException(
            status_code=400,
            error_code=ErrorCode.INVALID_RESUME_ACTION,
            message="edited_output is required when action='edit'.",
        )

    resume_value = {"action": body.action, "edited_output": body.edited_output, "reason": body.reason}
    sqlite_util.log_event(user_id, run_id, "RUN_RESUMED", f"action={body.action}")

    try:
        await graph.ainvoke(Command(resume=resume_value), config=_config(run_id))
    except Exception as e:
        raise APIException(
            status_code=500,
            error_code=ErrorCode.GRAPH_EXECUTION_FAILED,
            message="Resuming the run failed.",
            details=str(e),
        ) from e

    snapshot = await graph.aget_state(_config(run_id))
    response = build_status_response(run_id, snapshot)

    if response.status == "completed":
        sqlite_util.log_event(user_id, run_id, "RUN_COMPLETED", "Run completed")

    return response
