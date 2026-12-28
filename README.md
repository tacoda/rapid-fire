# rapid-fire — 45 iii apps in one repo

A rapid-fire tour of what you can build on [iii](https://iii.dev) — the
process communication engine. One repo, 45 swappable profiles, each showing
a different architectural shape. Switch between them with a single command.

> **iii 0.28.1** · Uses the **observer API** (0.26+) — `worker.observe()`
> replaces the deprecated trigger system. `worker.call()` replaces
> `worker.trigger()`.

## Quick start

```sh
# One-time setup (creates Python venv with iii-sdk)
./setup

# List all profiles
./switch list

# Switch to a profile (by number or name)
./switch 1          # echo — the smallest possible app
./switch web-api    # or by name
./switch 40         # webhook-dispatcher — reliable webhook delivery
./switch 45         # polyglot — best language for each job

# Start the engine (in your terminal, so you can see the output)
iii compose --up

# In another terminal, call functions
iii call echo::hello --json '{"name":"world"}'
```

## The 45 profiles

### Act 1 — Foundations (the primitives)

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 1 | `echo` | One worker, one function. Hello world. | custom |
| 2 | `crud` | Persistent data with the state worker | state + custom |
| 3 | `web-api` | HTTP endpoints from functions | http + state + custom |
| 4 | `queue` | Async work with retries and DLQ | queue + custom |
| 5 | `cron` | Scheduled execution | cron + state + custom |

### Act 2 — Data & integration patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 6 | `etl-pipeline` | Fetch → transform → store | scrapling + fp + state + cron |
| 7 | `event-sourcing` | Append-only log + projections | iii-stream + state + custom |
| 8 | `file-watcher` | Function-based events (0.26+ pattern) | state + custom |
| 9 | `webhook-receiver` | HTTP in → queue → async process | http + queue + state + custom |
| 10 | `realtime-dashboard` | Live updates via state observers | stream + state + http + custom |

### Act 3 — Agentic foundations

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 11 | `harness` | Basic agent turn (LLM in the loop) | harness + session-manager + llm-router + provider |
| 12 | `agentic-queue` | Human-in-the-loop agent work | queue + harness + approval-gate + shell |
| 13 | `rag-pipeline` | Agents with knowledge (RAG) | document + fp + state + harness |

### Act 4 — Automation & workflows

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 14 | `ci-pipeline` | Build → test → deploy (deterministic) | queue + shell + state + custom |
| 15 | `workflow-engine` | Saga pattern with compensation | queue + state + custom |
| 16 | `factory` | Full agentic CI/CD | queue + harness + github + worktree + approval-gate |
| 17 | `full-stack` | Every primitive on one bus | http + queue + state + stream + cron + harness + shell + fp + console |

### Act 5 — Production agentic patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 18 | `multi-agent` | Supervisor spawns sub-agents (`harness::spawn`) | harness + shell + state + custom |
| 19 | `code-review-bot` | Automated PR reviews via webhooks | http + queue + github + harness + approval-gate |
| 20 | `agent-evals` | Agent quality testing & regression | harness + state + custom |
| 21 | `agent-memory` | Cross-session personalization | memory + harness + custom |
| 22 | `sandboxed-agent` | Safe code execution in microVMs | harness + shell + iii-sandbox |
| 23 | `incident-response` | Automated ops: detect → investigate → approve | cron + shell + harness + approval-gate |
| 24 | `content-moderation` | AI-moderated content pipeline | http + queue + harness + approval-gate |
| 25 | `agentic-search` | Autonomous web research | scrapling + fp + harness + custom |
| 26 | `doc-processor` | AI document understanding | http + queue + document + pdf + harness |
| 27 | `code-migrator` | Automated refactoring with PRs | worktree + shell + github + harness + approval-gate |

### Act 6 — Infrastructure & integration patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 28 | `pub-sub-broadcast` | Observers as pub/sub — one event, many subscribers | state + custom |
| 29 | `rate-limiter` | Token bucket rate limiting backed by state | http + state + custom |
| 30 | `cache-aside` | Cache-aside pattern with TTL | http + state + custom |
| 31 | `circuit-breaker` | Resilience pattern with failure tracking | http + state + custom |
| 32 | `batch-processor` | Scheduled batch jobs (cron + state) | cron + state + custom |
| 33 | `notification-fanout` | One event → multiple notification channels | state + custom |
| 34 | `data-sync` | Bi-directional data sync via state observers | state + custom |
| 35 | `api-gateway` | Path-based routing to multiple backends | http + state + custom |
| 36 | `feature-flags` | Runtime feature toggling with percentage rollouts | http + state + custom |
| 37 | `search-indexer` | Inverted index search with fp + state + http | fp + state + http + custom |
| 38 | `metrics-aggregator` | Counters, gauges, aggregation, /metrics endpoint | state + cron + http + custom |
| 39 | `file-processor` | Directory watcher + queue-based file pipeline | state + queue + custom |
| 40 | `webhook-dispatcher` | Reliable outbound webhook delivery with retries | queue + state + http + custom |

### Act 7 — Observability, tooling & advanced patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 41 | `logs` | Centralized log aggregation via pub-sub | queue + state + custom |
| 42 | `console` | iii console for monitoring and debugging | console + state + queue + cron + http + custom |
| 43 | `ide` | Agentic development environment (ADE) | state + queue + shell + http + llm-router + custom |
| 44 | `distributed` | Cross-server function calls via gateway pattern | state + http + custom (multi-engine) |
| 45 | `polyglot` | Best language for each job — Python, TS, Rust, Go, Shell | state + queue + http + custom |

## The observer API (iii 0.26+)

All profiles use the **observer API** introduced in iii 0.26.0, which
replaced the deprecated trigger system:

```python
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="my-worker"))

# Register a function
worker.register_function("my::handler", my_handler)

# Observe an event source (replaces old registerTrigger)
worker.observe(
    {"function_id": "http::on-request", "args": {"method": "GET", "path": "/api"}},
    "my::handler",
)

# Call a function (replaces old worker.trigger)
result = worker.call({"function_id": "state::get", "payload": {"scope": "s", "key": "k"}})

# Fire-and-forget
worker.call({"function_id": "my::event", "payload": {...}, "action": CallAction.Void()})
```

### Observer source mapping (old trigger → new observer)

| Old trigger | New observer source |
|---|---|
| `{"function_id": "http", "args": {"api_path": "/x", "http_method": "GET"}}` | `{"function_id": "http::on-request", "args": {"method": "GET", "path": "/x"}}` |
| `{"function_id": "cron", "args": {"expression": "..."}}` | `{"function_id": "cron::on-tick", "args": {"expression": "..."}}` |
| `{"function_id": "durable:subscriber", "args": {"queue": "tasks"}}` | `{"function_id": "queue::on-message", "args": {"topic": "tasks"}}` |
| `{"function_id": "state", "args": {"scope": "s"}}` | `{"function_id": "state::on-changed", "args": {"scope": "s"}}` |
| `register_trigger_type(...)` | Register a function, call it to emit, observe it to react |

### Video series format

Each profile is designed as a standalone video episode. The `script.html`
file provides a teleprompter-style script for recording. Each profile's
README includes setup, demo commands, and talking points.

## Requirements

- iii 0.28.1+ (`iii update self`)
- Python 3.11+ (for custom workers)
- An LLM provider API key for agentic profiles (11-13, 16-27)
- A GitHub token for profiles 16, 19, 27

## LLM Provider Setup

All agentic profiles default to **Mistral** (`provider-mistral`). The API
key lives in a single root-level `.env.models` file — shared across all
profiles, never overwritten by `switch`.

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY=your-key-here
```

### Swapping providers

Change two things: (1) `III_ROUTER_DEFAULT_PROVIDER` and
`III_ROUTER_DEFAULT_MODEL` in `.env.models`, and (2) the provider worker
in the profile's `worker-compose.yaml`.

Available: `provider-mistral`, `provider-anthropic`, `provider-openai`,
`provider-openai-codex`, `provider-xai`, `provider-openrouter`,
`provider-deepseek`.

## How it works

```
rapid-fire/
├── switch              # Profile switcher (stop → copy → print start cmd)
├── setup               # One-time: create .venv with iii-sdk
├── script.html         # Video teleprompter (iii.dev design system)
├── .env.models.template # Provider config template (committed)
├── .env.models         # Your API keys (gitignored, shared across profiles)
├── worker-compose.yaml # Active profile's compose file (overwritten on switch)
├── workers/            # Active profile's custom workers (overwritten on switch)
├── .active-profile     # Tracks which profile is running
├── profiles/
│   ├── 01-echo/
│   │   ├── README.md           # Full documentation
│   │   ├── worker-compose.yaml # Worker definitions
│   │   └── workers/
│   │       └── echo/
│   │           ├── main.py     # Custom worker code (observer API)
│   │           └── requirements.txt
│   ├── 02-crud/
│   └── ... (45 total)
└── README.md           # This file
```

Each profile is self-contained. The `switch` script:
1. Stops the running engine (`iii kill --port 49134`)
2. Copies the profile's `worker-compose.yaml` to the root
3. Copies the profile's `workers/` to the root
4. Copies profile-specific `.env` / `.env.forge` files
5. **Preserves** your root-level `.env.models` (never overwritten)
6. Fixes run script paths to use the shared `.venv`
7. Prints `iii compose --up` as the next step

## Adding your own profile

```sh
mkdir -p profiles/41-my-app/workers/my-worker
# Write worker-compose.yaml, main.py (using observer API), requirements.txt
./switch list    # your profile appears automatically
./switch 41      # switch to it
```
