# 08 — Custom trigger types

Register a custom `fs::watch` trigger type. When a file changes, the engine fires bound functions. No polling — the worker pushes events onto the bus.

## What this proves

registerTriggerType is the deepest leverage in iii. Turn any native event source (files, webhooks, DB changes) into a first-class trigger that any worker can bind to.

## Workers

- `state` (package://) — event logging
- `watcher` (custom, path://) — publishes fs::watch trigger type + handler

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 8
iii compose --up

# In another terminal, create/modify files:
mkdir -p data/watched
echo "hello" > data/watched/test.txt
echo "world" >> data/watched/test.txt

# Check the logged events:
iii call state::list --json '{"scope":"fs-events"}'
```

## Switch

```sh
./switch 08
iii compose --up
```
