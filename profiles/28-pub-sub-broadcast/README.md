# 28 — Pub/sub broadcast with multiple subscribers

One publisher, many subscribers. An event fired on a function is received by every observer — no message queue, no consumer groups. Pure broadcast.

## What this proves

That observers are inherently pub/sub. One function call fans out to every observer. No queue worker needed for broadcast patterns.

## Workers

- `state` (package://) — event log
- `broadcaster` (custom, path://) — publisher + 3 subscribers

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 28
iii compose --up

# Fire an event — all 3 subscribers receive it:
iii call broadcaster::publish --json '{"event":"user.signup","data":{"user":"alice"}}'

# Check that all subscribers logged it:
iii call state::list --json '{"scope":"submissions"}'
```

## Switch

```sh
./switch 28
iii compose --up
```
