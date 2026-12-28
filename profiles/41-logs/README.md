# 41 — Centralized Logging

Structured log aggregation using pub-sub. An app worker publishes log events to a `logs` topic; a collector worker consumes them and stores them in the state worker, organized by level.

## What it demonstrates

- **Pub-sub for observability** — logs as events on a topic
- **Queue observer** (`queue::on-message`) for consuming log streams
- **State worker** for log storage and querying
- **Multi-worker pipeline** — producer → queue → consumer → state

## Try it

```bash
./switch 41
iii compose --up

# Generate logs
iii call app::do_work --json '{"task":"process_order","level":"info"}'
iii call app::do_work --json '{"task":"process_order","level":"error"}'

# Query logs
iii call collector::query --json '{"level":"error"}'
iii call collector::query --json '{"level":"info"}'
iii call collector::stats --json '{}'
```
