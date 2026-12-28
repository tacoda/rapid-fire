# 29 — Token bucket rate limiting

Rate limit HTTP endpoints using a token bucket algorithm backed by the state worker. Configurable limits per route, with headers showing remaining quota.

## What this proves

That state can back infrastructure patterns. The rate limiter uses state::update with atomic increment/decrement for thread-safe token counting.

## Workers

- `http` (package://) — rate-limited endpoints
- `state` (package://) — token bucket storage
- `limiter` (custom, path://) — rate limiting logic

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 29
iii compose --up

# These succeed (within limit):
for i in 1 2 3 4 5; do
  curl -s http://127.0.0.1:3111/api/data | head -1
done

# These get 429 (rate limited):
for i in 6 7 8 9 10; do
  curl -s -o /dev/null -w "%{http_code}
" http://127.0.0.1:3111/api/data
done
```

## Switch

```sh
./switch 29
iii compose --up
```
