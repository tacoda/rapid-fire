# 34 — Bi-directional data sync

Keep two state scopes in sync. Changes in scope A propagate to scope B and vice versa. Conflict resolution: last-write-wins with vector clocks.

## What this proves

State observers for data synchronization. Changes in one scope trigger updates in another. Demonstrates reactive data pipelines.

## Workers

- `state` (package://) — two scopes to sync
- `sync` (custom, path://) — sync logic with conflict resolution

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 34
iii compose --up

# Write to scope A:
iii call state::set --json '{"scope":"scope_a","key":"user_1","value":{"name":"Alice"}}'

# Check scope B — it syncs automatically:
iii call state::get --json '{"scope":"scope_b","key":"user_1"}'

# Write to scope B:
iii call state::set --json '{"scope":"scope_b","key":"user_1","value":{"name":"Alice Smith"}}'

# Check scope A — it syncs back:
iii call state::get --json '{"scope":"scope_a","key":"user_1"}'
```

## Switch

```sh
./switch 34
iii compose --up
```
