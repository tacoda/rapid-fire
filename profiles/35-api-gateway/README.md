# 35 — API gateway with route-based backends

Single HTTP entry point routing to multiple backend services. Path-based routing, request transformation, and response aggregation.

## What this proves

HTTP observers for gateway patterns. One port, multiple backends. Route by path prefix, transform requests, aggregate responses.

## Workers

- `http` (package://) — gateway entry point
- `state` (package://) — route config
- `gateway` (custom, path://) — routing logic + mock backends

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 35
iii compose --up

# Route to users backend:
curl http://127.0.0.1:3111/users/123

# Route to orders backend:
curl http://127.0.0.1:3111/orders/456

# Aggregated endpoint (calls both):
curl http://127.0.0.1:3111/dashboard/123
```

## Switch

```sh
./switch 35
iii compose --up
```
