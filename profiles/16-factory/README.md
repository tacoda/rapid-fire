# 16 — Full agentic CI/CD

The complete agentic factory: GitHub issue → agent plans → worktree → implements → tests → PR → human approves → merge.

## What this proves

The full hybrid pipeline: non-agentic queue routing and state tracking, agentic planning and implementation, human gate before merge. Every step on the bus.

## Workers

- `queue` + `state` — job tracking
- `harness` + `session-manager` + `llm-router` + `provider-mistral` — agent
- `approval-gate` — human merge approval
- `shell` + `worktree` + `github` — code operations
- `factory` (custom, path://) — pipeline orchestrator

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY

cp profiles/16-factory/.env.forge .env.forge
# Edit .env.forge — set GITHUB_TOKEN
```

## Demo

```sh
./switch 16
iii compose --up

# Submit an issue:
iii call factory::submit --json '{
  "repo": "my-app",
  "issue": "Add a health check endpoint"
}'

# Watch it move through: plan → implement → test → PR → approve:
iii call factory::status --json '{}'
iii call approval::list-pending --json '{}'
```

## Switch

```sh
./switch 16
iii compose --up
```
