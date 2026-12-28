# 10 — Live updates via state triggers

Combine `iii-stream` (event log), `state` triggers (react to changes), and `http` (serve the current view). Write anywhere, dashboard updates.

## What this proves

State triggers fire on every write. Bind a function to a scope and it runs automatically after each mutation — no polling, no manual wiring.

## Workers

- `iii-stream` (package://) — event log
- `state` (package://) — metric storage + change triggers
- `http` (package://) — dashboard endpoint
- `dashboard` (custom, path://) — ties it together

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 10
iii compose --up

# Update a metric — the state trigger fires automatically:
iii call dashboard::set_metric --json '{"name":"requests","value":42}'
iii call dashboard::set_metric --json '{"name":"errors","value":3}'

# Read the current dashboard (includes recent events from the stream):
curl http://127.0.0.1:3111/dashboard
```

## Switch

```sh
./switch 10
iii compose --up
```
