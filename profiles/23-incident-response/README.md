# 23 — Automated ops investigation

Cron detects an anomaly → agent investigates logs and metrics → proposes a fix → human approves before execution. Hybrid agentic/non-agentic ops.

## What this proves

Hybrid ops: cron (non-agentic) detects the anomaly, the agent (agentic) investigates, a human (approval-gate) approves the fix. Each step uses the right level of autonomy.

## Workers

- `cron` — periodic health checks
- `shell` — log/metric investigation
- `harness` + `provider-mistral` — investigation agent
- `approval-gate` — fix approval
- `state` — incident tracking
- `responder` (custom, path://) — alert handler + investigation dispatcher

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 23
iii compose --up

# Simulate an alert:
iii call responder::alert --json '{
  "service": "api",
  "metric": "error_rate",
  "value": 0.15,
  "threshold": 0.05
}'

# Or wait for the cron health check (every 30s).
# The agent investigates and proposes a fix.
# Check pending approvals:
iii call approval::list-pending --json '{}'
```

## Switch

```sh
./switch 23
iii compose --up
```
