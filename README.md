# Multi-Agent Orchestrator Template — Intermediate Tier

[#multi-agent-orchestrator-template-intermediate-tier](#multi-agent-orchestrator-template-intermediate-tier)

A step up from the POC tier: real per-user JWT auth, durable run state that survives a restart (SQLite-backed), enforced run ownership between users, and a queryable audit trail. Still LangGraph under the hood, still no external infra beyond the LLM provider itself. 🔐💾

## Which tier do I need?

[#which-tier-do-i-need](#which-tier-do-i-need)

| Tier | Use it when... | Link |
| --- | --- | --- |
| POC | You're prototyping the agent flow itself. In-memory state, minutes to first run. | [agent-template-orchestrator-poc](https://github.com/MettaSurendhar/agent-template-orchestrator-poc) |
| **Intermediate (this repo)** | You have real users who need their runs isolated from each other, and runs need to survive a restart. | — |
| Advanced (LangGraph) | You're deploying for a real team/organization: Postgres-backed state at scale, SSO, per-team isolation, a review queue. | [agent-template-orchestrator-advanced-langgraph](https://github.com/MettaSurendhar/agent-template-orchestrator-advanced-langgraph) |
| Advanced (AWS Strands) | Same production-grade feature set as Advanced (LangGraph), built on AWS Strands Agents SDK instead — pick based on which framework fits your stack/team. | [agent-template-orchestrator-advanced-strands](https://github.com/MettaSurendhar/agent-template-orchestrator-advanced-strands) |

Move down to POC if you don't yet have real user accounts and don't care whether runs survive a restart. Move up to one of the advanced tiers when you have multiple *teams* (not just users) needing isolation, need SSO, or need production-scale concurrent-write handling that SQLite isn't built for.

## Who is this for?

[#who-is-this-for](#who-is-this-for)

Developers who've validated the orchestration pattern at the POC tier and now have real users whose runs need to be genuinely isolated from each other — not just conceptually separate, but actually enforced so one user can't see or resume another's run — plus runs that need to survive an app restart instead of vanishing.

## Table of Contents

[#table-of-contents](#table-of-contents)

| Section | Link |
| --- | --- |
| Overview | [Overview](#overview) |
| Repo Structure | [Repo Structure](#repo-structure) |
| Features | [Features](#features) |
| Setup | [Setup](#setup) |
| Usage | [Usage](#usage) |
| Working with AI Coding Agents | [Working with AI Coding Agents](#working-with-ai-coding-agents) |
| Creating a Good README | [Creating a Good README](#creating-a-good-readme) |
| Contribution | [Contribution](#contribution) |
| License | [License](#license) |

---

## Overview

[#overview](#overview)

Register, log in, start an orchestration run — a Supervisor dynamically routes across specialist agents just like the POC tier, but now runs are owned by the authenticated user, persist across restarts, and every action is captured in an audit log you can query.

## Repo Structure

[#repo-structure](#repo-structure)

- **[src/api/orchestrator](./src/api/orchestrator/README.md):** The graph itself — state schema, supervisor, specialists, graph construction (now checkpointer-injected).
- **[src/api/routers](./src/api/routers/README.md):** `/auth`, `/runs`, `/audit`.
- **[src/api/schemas](./src/api/schemas/README.md):** Pydantic request/response models.
- **[src/api/utils](./src/api/utils/README.md):** SQLite persistence (users, run ownership, audit log) and password hashing.
- **[src/api/middleware](./src/api/middleware/README.md):** JWT auth.
- **[src/api/client](./src/api/client/README.md):** The structured-JSON LLM call every agent uses.
- **[src/api/exceptions](./src/api/exceptions/README.md):** Error handling pattern.

## Features

[#features](#features)

- **Everything from the POC tier**: dynamic Supervisor routing, 5 example specialists, optional per-agent human review, full audit trail per run. 🧭
- **Durable run state**: `AsyncSqliteSaver`-backed checkpointing — a paused run survives an app restart, verified by an actual restart-simulation test in `tests/`. 💾
- **Per-user JWT auth** (register/login), with runs genuinely isolated between users — not just by convention, enforced by an ownership check on every read/resume. 🔐
- **Queryable audit trail**: registrations, logins, and every run lifecycle event, queryable via `/audit`. 🧾
- **Run history**: `GET /runs` lists everything a user has started. 📋

## Setup

[#setup](#setup)

See [`setup.md`](./setup.md).

## Usage

[#usage](#usage)

See [`usage.md`](./usage.md) for the full register → login → start → pause → resume → audit flow.

## Working with AI Coding Agents

[#working-with-ai-coding-agents](#working-with-ai-coding-agents)

See [`CLAUDE.md`](./CLAUDE.md).

## Creating a Good README

[#creating-a-good-readme](#creating-a-good-readme)

See [`good-readme.md`](./good-readme.md).

## Contribution

[#contribution](#contribution)

See [`contributing.md`](./contributing.md).

## License

[#license](#license)

MIT — see [LICENSE](./LICENSE).

---

## [🌟 Star this Repository](#)
