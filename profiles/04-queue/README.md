# 04 — Durable queues with retries and DLQ

Add the `queue` worker. Publish work to a topic, a consumer processes it with automatic retries and a dead-letter queue.

## What this proves

Fire-and-forget becomes reliable async processing. The queue handles retries, backoff, and DLQ — your consumer just processes messages.

## Workers

- `queue` (package://) — durable topic queues
- `processor` (custom, path://) — consumes from the 'tasks' topic

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 4
iii compose --up

# Publish a task that succeeds:
iii call iii::durable::publish --json '{"queue":"tasks","data":{"kind":"resize","image":"cat.png"}}'

# Publish a task that fails (watch it retry 3x then land in DLQ):
iii call iii::durable::publish --json '{"queue":"tasks","data":{"kind":"explode"}}'

# Check the dead-letter queue:
iii call engine::queue::dlq_messages --json '{"queue":"tasks"}'

# Redrive a failed message:
iii call iii::queue::redrive --json '{"queue":"tasks"}'
```

## Switch

```sh
./switch 04
iii compose --up
```
