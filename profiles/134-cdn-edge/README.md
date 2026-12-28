# 134 — CDN / Edge Caching

The edge pattern: cache at the edge (close to users), serve stale-while-revalidate,
purge on deploy. On iii the gateway (35/44) or a proxy in front of the http worker is
the edge; object storage (51) is the origin.

## Try it

```sh
./switch 134
iii compose --up

curl -i localhost:8080/edge/page           # MISS -> origin, then cached
curl -i localhost:8080/edge/page           # HIT (x-cache header)
iii call edge::purge --json '{"body":{"path":"/edge/page"}}'
curl -i localhost:8080/edge/page           # MISS again after purge
iii call edge::stats --json '{}'
```

## Functions

| Function | Purpose |
|---|---|
| `edge::serve` | cache-aside with HIT/MISS + stale-while-revalidate |
| `edge::purge` | purge a path (called on deploy, 116) |
| `edge::stats` | hit/miss counts |
