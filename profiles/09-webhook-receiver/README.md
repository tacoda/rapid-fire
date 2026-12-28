# 09 — HTTP in → queue → async process

An HTTP endpoint receives webhooks, validates them, and pushes them onto a queue for async processing. Accept fast, process later, never lose an event.

## What this proves

The classic integration pattern: HTTP 202 + queue. The sender gets an immediate response; processing happens reliably in the background.

## Workers

- `http` (package://) — webhook endpoint
- `queue` (package://) — async processing
- `state` (package://) — processed results
- `receiver` (custom, path://) — webhook handler + queue consumer

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 9
iii compose --up

# Send a webhook:
curl -X POST http://127.0.0.1:3111/webhooks/orders \
  -H 'Content-Type: application/json' \
  -d '{"order_id":"ord_123","amount":99.99,"customer":"alice"}'
# → 202 Accepted (processed async)

# Check what was processed:
iii call state::list --json '{"scope":"orders"}'
```

## Switch

```sh
./switch 09
iii compose --up
```
