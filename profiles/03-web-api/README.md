# 03 — HTTP endpoints from functions

Add the `http` worker. Your functions become HTTP endpoints — reachable from curl, browsers, webhooks, anything that speaks HTTP.

## What this proves

The http worker translates HTTP requests into function invocations. Your handler code is identical whether called via HTTP or iii call.

## Workers

- `http` (package://) — exposes functions as HTTP routes
- `state` (package://) — persistence
- `api` (custom, path://) — route handlers bound to http triggers

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 3
iii compose --up

curl -X POST http://127.0.0.1:3111/notes \
  -H 'Content-Type: application/json' \
  -d '{"title":"Ship it"}'

curl http://127.0.0.1:3111/notes
curl http://127.0.0.1:3111/notes/abc12345
curl -X PUT http://127.0.0.1:3111/notes/abc12345 \
  -H 'Content-Type: application/json' -d '{"title":"Shipped!"}'
curl -X DELETE http://127.0.0.1:3111/notes/abc12345
curl http://127.0.0.1:3111/health
```

## Switch

```sh
./switch 03
iii compose --up
```
