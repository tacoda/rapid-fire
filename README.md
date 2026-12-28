# rapid-fire — 27 iii apps in one repo

A rapid-fire tour of what you can build on [iii](https://iii.dev) — the
process communication engine. One repo, 27 swappable profiles, each showing
a different architectural shape. Switch between them with a single command.

## Quick start

```sh
# One-time setup (creates Python venv with iii-sdk)
./setup

# List all profiles
./switch list

# Switch to a profile (by number or name)
./switch 1          # echo — the smallest possible app
./switch web-api    # or by name
./switch 27         # code-migrator — the most complex

# Start the engine (in your terminal, so you can see the output)
iii compose --up

# In another terminal, call functions
iii call echo::hello --json '{"name":"world"}'

# Switch to a different profile
# (first stop the engine with Ctrl-C or: iii kill --port 49134)
./switch 2
iii compose --up
```

Each switch stops the current engine, copies the new profile's files into
place, and prints the start command. Takes about 2 seconds.

## The 27 profiles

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
| 8 | `file-watcher` | Custom trigger types (reactive FS) | state + custom |
| 9 | `webhook-receiver` | HTTP in → queue → async process | http + queue + state + custom |
| 10 | `realtime-dashboard` | Live updates via state triggers | stream + state + http + custom |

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

## Video tutorial script

### Cold open (0:00–0:30)

> "iii is a process communication engine. Every app is a set of workers
> talking over a bus. Let me show you 27 different apps — same engine,
> same primitives, radically different shapes. Watch how fast I can switch
> between them."

```sh
./switch list    # show all 27
```

### Act 1: Foundations (0:30–3:00)

**Profile 1 — echo**
> "The smallest possible iii app. One Python file, one function. That's it."

```sh
./switch 1
iii call echo::hello --json '{"name":"world"}'
iii call echo::add --json '{"a":2,"b":3}'
```

**Profile 2 — crud**
> "Add the state worker. Now we have persistent CRUD. Same engine, two workers."

```sh
./switch 2
iii call notes::create --json '{"title":"Buy milk","body":"2% please"}'
iii call notes::list --json '{}'
```

**Profile 3 — web-api**
> "Add the http worker. Your functions are now HTTP endpoints."

```sh
./switch 3
curl -X POST http://127.0.0.1:3111/notes -H 'Content-Type: application/json' -d '{"title":"Ship it"}'
curl http://127.0.0.1:3111/notes
```

**Profile 4 — queue**
> "Add the queue worker. Work happens async, with retries and a dead-letter queue."

```sh
./switch 4
iii call iii::durable::publish --json '{"queue":"tasks","data":{"kind":"resize","image":"cat.png"}}'
iii call iii::durable::publish --json '{"queue":"tasks","data":{"kind":"explode"}}'
iii call engine::queue::dlq_messages --json '{"queue":"tasks"}'
```

**Profile 5 — cron**
> "Add the cron worker. Now it runs on a schedule. Watch the heartbeat counter."

```sh
./switch 5
# wait 5 seconds
iii call state::get --json '{"scope":"cron","key":"heartbeat_count"}'
```

### Act 2: Data patterns (3:00–6:00)

**Profile 6 — etl-pipeline**
> "Chain existing workers with fp::pipe. Fetch, transform, store — no plumbing code."

**Profile 7 — event-sourcing**
> "Every change is an event. The balance is a projection, never stored directly."

```sh
./switch 7
iii call bank::deposit --json '{"account":"alice","amount":100}'
iii call bank::withdraw --json '{"account":"alice","amount":30}'
iii call bank::balance --json '{"account":"alice"}'
```

**Profile 8 — file-watcher**
> "Custom trigger types. Turn any native event source into a first-class trigger."

```sh
./switch 8
echo "hello" > data/watched/test.txt
# watch the state worker log the event
```

### Act 3: Agentic (6:00–10:00)

**Profile 11 — harness**
> "Now we add the harness. An LLM is on the bus. This is the foundation of
> every agentic system."

```sh
./switch 11
iii call harness::send --json '{"session_id":"demo","message":"What is 2+2?"}'
```

**Profile 12 — agentic-queue**
> "Queue + harness + approval-gate. Agents do work, but sensitive actions
> need human approval."

**Profile 18 — multi-agent**
> "This is the most powerful primitive: harness::spawn. One agent delegates
> to sub-agents, fans out, collects results."

```sh
./switch 18
iii call coordinator::research --json '{"topic":"iii","aspects":["architecture","use cases"]}'
```

### Act 4: Production patterns (10:00–14:00)

**Profile 23 — incident-response**
> "Cron detects an anomaly. An agent investigates. A human approves the fix.
> Hybrid agentic/non-agentic ops."

**Profile 16 — factory**
> "The full agentic CI/CD factory. Issue to merged PR, with a human gate."

**Profile 27 — code-migrator**
> "Automated refactoring. Agent analyzes, creates a worktree, makes changes,
> runs tests, opens a PR. You approve the merge."

### Closing (14:00–15:00)

> "27 apps. One engine. Four primitives — workers, functions, triggers,
> and the bus that connects them. The shape of your app is just which
> workers you put on the bus and how they're wired together. That's iii."

```sh
./switch list
```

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
# 1. Copy the template and fill in your key
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY=your-key-here

# 2. That's it. All agentic profiles use Mistral by default.
```

### Swapping providers

To use a different provider, change **two things**:

**1. In `.env.models`** — set the default provider and model:
```sh
III_ROUTER_DEFAULT_PROVIDER=anthropic    # or: openai, xai, openrouter, deepseek
III_ROUTER_DEFAULT_MODEL=claude-sonnet-4-20250514
```

**2. In the profile's `worker-compose.yaml`** — swap the provider worker:
```yaml
# Change this:
  provider-mistral:
    worker: package://provider-mistral
    version: "0.1.0"
    env_file: [./.env.models]

# To this:
  provider-anthropic:
    worker: package://provider-anthropic
    version: "1.3.2"
    env_file: [./.env.models]
```

Available providers: `provider-mistral`, `provider-anthropic`,
`provider-openai`, `provider-openai-codex`, `provider-xai`,
`provider-openrouter`, `provider-deepseek`.

### GitHub profiles (16, 19, 27)

```sh
cp profiles/16-factory/.env.forge .env.forge
# Edit .env.forge and set GITHUB_TOKEN
```

## How it works

```
rapid-fire/
├── switch              # Profile switcher (stop → copy → print start cmd)
├── setup               # One-time: create .venv with iii-sdk
├── .env.models.template # Provider config template (committed)
├── .env.models         # Your API keys (gitignored, shared across profiles)
├── worker-compose.yaml # Active profile's compose file (overwritten on switch)
├── workers/            # Active profile's custom workers (overwritten on switch)
├── .active-profile     # Tracks which profile is running
├── profiles/
│   ├── 01-echo/
│   │   ├── README.md           # One-line description
│   │   ├── worker-compose.yaml # Worker definitions
│   │   └── workers/
│   │       └── echo/
│   │           ├── main.py     # Custom worker code
│   │           └── requirements.txt
│   ├── 02-crud/
│   └── ... (27 total)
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

You then start the engine yourself with `iii compose --up` — this way you
see the startup output, which is better for demos and debugging.

## Adding your own profile

```sh
mkdir -p profiles/28-my-app/workers/my-worker
# Write worker-compose.yaml, main.py, requirements.txt
./switch list    # your profile appears automatically
./switch 28      # switch to it
```
