# 07 — Append-only event log + projections

Use `iii-stream` as an event store. A `bank` worker appends events (deposit, withdraw) and projects the balance by replaying the stream.

## What this proves

Event sourcing: every change is an event. The current state is a projection built by replaying events. Audit trail for free.

## Workers

- `iii-stream` (package://) — append-only event log
- `state` (package://) — auxiliary storage
- `bank` (custom, path://) — event-sourced account operations

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 7
iii compose --up

iii call bank::deposit --json '{"account":"alice","amount":100}'
iii call bank::deposit --json '{"account":"alice","amount":50}'
iii call bank::withdraw --json '{"account":"alice","amount":30}'

# Balance is projected by replaying events — never stored directly:
iii call bank::balance --json '{"account":"alice"}'
# → {"account":"alice","balance":120,"event_count":3}

# See the full event history:
iii call bank::history --json '{"account":"alice"}'
```

## Switch

```sh
./switch 07
iii compose --up
```
