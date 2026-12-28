# 15 — Saga pattern with compensation

A saga-style workflow engine built from `queue` + `state`. Multi-step processes with automatic compensation (rollback) when a step fails.

## What this proves

The saga pattern: if any step fails, all completed steps are compensated in reverse order. Distributed transactions without distributed locks.

## Workers

- `queue` (package://) — step coordination
- `state` (package://) — workflow state machine
- `workflow` (custom, path://) — saga orchestrator

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 15
iii compose --up

# Happy path (reserve → charge → ship):
iii call workflow::start --json '{"order_id":"ord_1","amount":99,"item":"widget"}'

# Failure path (amount > 1000 triggers payment failure → compensation):
iii call workflow::start --json '{"order_id":"ord_2","amount":9999,"item":"widget"}'

# Check the workflow state and history:
iii call workflow::status --json '{"order_id":"ord_2"}'
```

## Switch

```sh
./switch 15
iii compose --up
```
