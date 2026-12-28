# 133 — Redis (cache / pub-sub / rate-limit) via Docker

A real Redis as a iii service: cache-aside (30), pub-sub, and rate limiting (29)
against an actual Redis in Docker — not just the state worker.

## Try it

```sh
./switch 133
iii compose --up

iii call redis::setup --json '{}'                    # docker run redis
iii call redis::set --json '{"body":{"key":"k1","value":"v1","ttl":60}}'
iii call redis::get --json '{"body":{"key":"k1"}}'
iii call redis::ratelimit --json '{"body":{"key":"ip:1.2.3.4","limit":5,"window":60}}'
curl -X POST localhost:8080/redis/get -d '{"key":"k1"}'
```

## Functions

| Function | Purpose |
|---|---|
| `redis::setup` | start redis container (idempotent) |
| `redis::get` / `redis::set` | cache ops with TTL |
| `redis::ratelimit` | fixed-window rate limit (the 29 pattern on real Redis) |
