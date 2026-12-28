# 05 — Scheduled execution

Add the `cron` worker. Bind functions to cron expressions. The engine fires them on schedule.

## What this proves

Cron expressions use 6 fields (seconds first). The worker fires functions on schedule — no separate scheduler process needed.

## Workers

- `cron` (package://) — schedules function invocations
- `state` (package://) — tracks run counts
- `jobs` (custom, path://) — three scheduled jobs

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 5
iii compose --up

# Wait 5 seconds, then check the heartbeat counter:
sleep 6
iii call state::get --json '{"scope":"cron","key":"heartbeat_count"}'
# → {"value":1} (increments every 5 seconds)

# Three schedules are running:
#   heartbeat    every 5s   (*/5 * * * * *)
#   stats_report every 1m   (0 * * * * *)
#   cleanup      every 2m   (0 */2 * * * *)
```

## Switch

```sh
./switch 05
iii compose --up
```
