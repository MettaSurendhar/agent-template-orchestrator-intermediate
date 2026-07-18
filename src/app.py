from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from api import settings
from api.exceptions.custom_exceptions import APIException, api_exception_handler
from api.middleware.auth_middleware import auth_middleware
from api.orchestrator.graph import build_graph
from api.routers import audit, auth, runs


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Open the checkpoint DB connection once at startup, build the graph, close at shutdown.

    AsyncSqliteSaver.from_conn_string is itself an async context manager tied to a single
    open DB connection — it needs to live for the whole app lifetime, not be opened fresh
    per-request. That's why the graph is built here (once) and stored on `app.state.graph`
    for routers to use, rather than as a module-level singleton like the POC tier does.
    """
    Path(settings.checkpoint_db_path).parent.mkdir(parents=True, exist_ok=True)

    async with AsyncSqliteSaver.from_conn_string(settings.checkpoint_db_path) as checkpointer:
        app.state.graph = build_graph(checkpointer)
        yield


app = FastAPI(title="Multi-Agent Orchestrator — Intermediate Tier", lifespan=lifespan)

app.middleware("http")(auth_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(APIException, api_exception_handler)

app.include_router(auth.router)
app.include_router(runs.router)
app.include_router(audit.router)


@app.get("/ping")
async def ping():
    """Health check."""
    return {"status": "OK"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=settings.app_host, port=settings.app_port, reload=True)
