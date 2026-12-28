# 19 — Automated PR reviews

GitHub webhook → agent reviews the diff → posts review comments. Sensitive actions (approving, merging) gated by approval-gate.

## What this proves

Webhook → queue → agent review → GitHub comments. The agent reads the diff, analyzes it, and posts review feedback. Approval-gate guards merging.

## Workers

- `http` — webhook receiver
- `queue` — review task distribution
- `github` — PR operations
- `harness` + `provider-mistral` — review agent
- `approval-gate` — sensitive action gating
- `reviewer` (custom, path://) — webhook handler + review dispatcher

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY

cp profiles/19-code-review-bot/.env.forge .env.forge
# Edit .env.forge — set GITHUB_TOKEN
```

## Demo

```sh
./switch 19
iii compose --up

# Simulate a GitHub webhook:
curl -X POST http://127.0.0.1:3111/webhooks/pull_request \
  -H 'Content-Type: application/json' \
  -d '{"action":"opened","pull_request":{"number":42,"title":"Add feature","body":"..."}}'

# The agent reviews the PR and posts comments via github::*
```

## Switch

```sh
./switch 19
iii compose --up
```
