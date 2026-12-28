# 08 — File watcher (function-based events)

Register a regular function `fs::changed` and call it when files change.
Other workers observe it with `worker.observe({"function_id": "fs::changed"}, "handler")`.

This is the 0.26+ pattern: **event sources are functions, not trigger types.**
Any worker can publish events by calling a function; any worker can react
by observing that function. No polling, no custom trigger types.

## What this proves

That the observer pattern replaces trigger types. A function IS an event
source. Call it to emit; observe it to react. This is simpler and more
flexible than the old trigger type system.

## Workers

- `state` (package://) — event logging
- `watcher` (custom, path://) — publishes `fs::changed` + observer handler

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 8
iii compose --up

# In another terminal:
mkdir -p data/watched
echo "hello" > data/watched/test.txt
echo "world" >> data/watched/test.txt

# Check the logged events:
iii call state::list --json '{"scope":"fs-events"}'
```

## Switch

```sh
./switch 8
iii compose --up
```
