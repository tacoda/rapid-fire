# 17 — Every primitive on one bus

HTTP + queue + state + stream + cron + harness + shell + fp + console + custom workers. The kitchen sink — every primitive on one bus.

## What this proves

Every iii primitive on one bus. HTTP creates a task → state stores it → state trigger fires → stream logs it → queue processes it → cron summarizes it → agent can query it. All connected through the engine.

## Workers

- `http`, `queue`, `state`, `iii-stream`, `cron` — data + scheduling
- `harness` + `session-manager` + `llm-router` + `provider-mistral` + `approval-gate` — agentic
- `shell`, `fp`, `console` — system + data + observability
- `app` (custom, path://) — ties everything together

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 17
iii compose --up

# HTTP: create a task (triggers state → stream → queue → reactive handler):
curl -X POST http://127.0.0.1:3111/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Build something cool","priority":"high"}'

# Dashboard: see tasks + recent events:
curl http://127.0.0.1:3111/dashboard

# Agent: ask about your tasks:
iii call harness::send --json '{
  "session_id": "fullstack",
  "message": "What tasks do I have? Use app::list_tasks.",
  "options": {"functions": {"allow": ["app::list_tasks"]}}
}'
```

## Switch

```sh
./switch 17
iii compose --up
```
