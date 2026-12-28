# 14 — Build → test → deploy

A CI system built from `queue` + `shell` + a custom `pipeline` worker. Commits trigger builds, builds run tests, tests gate deploys. Pure deterministic automation.

## What this proves

Each CI stage is a queue consumer. A stage publishes to the next stage's topic on success. Failed stages stop the pipeline. No agentic components — pure deterministic automation.

## Workers

- `queue` (package://) — stage coordination
- `state` (package://) — pipeline status tracking
- `shell` (package://) — command execution
- `pipeline` (custom, path://) — build/test/deploy stages

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 14
iii compose --up

# Trigger a CI run:
iii call pipeline::trigger --json '{"repo":"my-app","branch":"main","commit":"abc123"}'
# → {"ok":true,"run_id":"..."}

# Watch the status as it moves through build → test → deploy:
iii call state::get --json '{"scope":"ci","key":"<run_id>"}'
```

## Switch

```sh
./switch 14
iii compose --up
```
