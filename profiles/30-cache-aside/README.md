# 30 — Cache-aside pattern with TTL

Cache expensive computations in state with TTL. On cache miss, compute and store. On cache hit, return immediately. Classic cache-aside pattern.

## What this proves

That state works as a cache with TTL. The pattern: check cache → on miss compute + store → on hit return. Invalidation via state::delete.

## Workers

- `http` (package://) — cached endpoints
- `state` (package://) — cache storage
- `cache` (custom, path://) — cache-aside logic

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 30
iii compose --up

# First call: cache miss (slow, computes):
time curl -s http://127.0.0.1:3111/expensive

# Second call: cache hit (fast, from state):
time curl -s http://127.0.0.1:3111/expensive

# Invalidate the cache:
iii call cache::invalidate --json '{"key":"expensive"}'

# Third call: cache miss again:
time curl -s http://127.0.0.1:3111/expensive
```

## Switch

```sh
./switch 30
iii compose --up
```
