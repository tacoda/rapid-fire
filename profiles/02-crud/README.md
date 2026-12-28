# 02 — Persistent CRUD with state

Add the `state` worker for key-value persistence and a custom `notes` worker with create/read/update/delete/list functions.

## What this proves

Workers call each other through the bus. The notes worker triggers state:: functions — no direct connections, no shared memory.

## Workers

- `state` (package://) — shared KV store
- `notes` (custom, path://) — CRUD functions backed by state

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 2
iii compose --up

iii call notes::create --json '{"title":"Buy milk","body":"2% please"}'
# → {"id":"a1b2c3d4","title":"Buy milk","body":"2% please"}

iii call notes::list --json '{}'
# → {"notes":[{"id":"a1b2c3d4",...}]}

iii call notes::read --json '{"id":"a1b2c3d4"}'
iii call notes::update --json '{"id":"a1b2c3d4","title":"Buy oat milk"}'
iii call notes::delete --json '{"id":"a1b2c3d4"}'
```

## Switch

```sh
./switch 02
iii compose --up
```
