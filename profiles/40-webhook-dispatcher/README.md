# 40 — Reliable webhook delivery with retries

Dispatch webhooks to external endpoints with automatic retries, exponential backoff, and delivery tracking. Failed deliveries go to a DLQ for manual replay.

## What this proves

Queue for reliable delivery, state for tracking, http for the dispatch API. Simulates outbound webhook delivery with retry logic.

## Workers

- `queue` (package://) — delivery queue with retries
- `state` (package://) — delivery tracking
- `http` (package://) — dispatch API
- `dispatcher` (custom, path://) — delivery logic

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 40
iii compose --up

# Register a webhook endpoint:
iii call dispatcher::register --json '{"url":"https://example.com/hook","event":"order.created"}'

# Dispatch a webhook:
iii call dispatcher::dispatch --json '{"event":"order.created","data":{"order_id":"123"}}'

# Check delivery status:
iii call state::list --json '{"scope":"deliveries"}'
```

## Switch

```sh
./switch 40
iii compose --up
```
