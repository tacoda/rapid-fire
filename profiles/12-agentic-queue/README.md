# 12 — Human-in-the-loop agent work

Combine `queue` + `harness` + `approval-gate`. Work arrives on a queue, an agent processes it, and sensitive actions require human approval.

## What this proves

Agents do work, but sensitive actions (shell commands, file writes) are held for human approval. The queue decouples submission from execution.

## Workers

- `queue` (package://) — task distribution
- `harness` + `session-manager` + `llm-router` + `provider-mistral` — agent
- `approval-gate` (package://) — human approval for sensitive actions
- `shell` (package://) — system access (gated)
- `dispatcher` (custom, path://) — queue consumer → harness::send

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY=your-key-here
```

## Demo

```sh
./switch 12
iii compose --up

# Submit a task:
iii call iii::durable::publish --json '{
  "queue": "tasks",
  "data": {
    "instruction": "List the files in the current directory using shell::fs::ls"
  }
}'

# Check pending approvals:
iii call approval::list-pending --json '{}'
```

## Switch

```sh
./switch 12
iii compose --up
```
