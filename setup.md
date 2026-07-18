# Setup

[#setup](#setup)

## Prerequisites

- Python 3.10+ (3.12 recommended)
- An OpenAI API key, or AWS credentials with Bedrock access

## 1. Install

```bash
python -m venv .venv
source .venv/bin/activate
make install
```

## 2. Configure

```bash
cp .env.example .env
```

Set `JWT_SECRET` to a real random value (don't ship the default), and either `OPENAI_API_KEY` or Bedrock credentials.

## 3. Run

```bash
make run
```

## 4. Verify

```bash
curl http://localhost:8000/ping
# {"status": "OK"}
```

## 5. Run the tests

```bash
make test
```

This includes a test that specifically verifies state survives a simulated restart (a fresh checkpointer instance loading a paused run from disk) — worth rerunning after any change to `app.py`'s lifespan handler or `graph.py`.

## About the two SQLite files

- `SQLITE_PATH` — your application data: users, run ownership, audit log.
- `CHECKPOINT_DB_PATH` — LangGraph's own checkpoint store, holding actual graph execution state. Don't edit this file directly; only the compiled graph should write to it.

Both default to `./data/`, which is gitignored.

## Docker

```bash
docker build -t orchestrator-intermediate .
docker run --env-file .env -p 8000:8000 -v $(pwd)/data:/app/src/data orchestrator-intermediate
```

The volume mount matters — without it, both SQLite files (and therefore all users, runs, and audit history) disappear when the container stops.
