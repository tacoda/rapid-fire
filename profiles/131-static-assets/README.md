# 131 — Static Assets & SPA Hosting

Serve a static site (HTML/CSS/JS/images) and a single-page app from iii —
the http worker serves files, object storage (51) holds the blobs, state worker
tracks deploys.

## What it demonstrates

- Static file serving with correct content types + cache headers
- SPA fallback (all routes → index.html)
- Asset pipeline: hashed filenames, long-cache immutable assets, purge on deploy

## Try it

```sh
./switch 131
iii compose --up

curl -i localhost:8080/                  # index.html
curl -i localhost:8080/assets/app.js   # static asset with cache headers
curl -i localhost:8080/some/spa/route   # SPA fallback -> index.html
curl localhost:8080/assets/manifest     # asset manifest written by deploys
iii call static::deploy --json '{"body":{"version":"v2"}}'
```

## Functions

| Function | Purpose |
|---|---|
| `static::deploy` | record a deploy (version) + write asset manifest |
| `static::manifest` | current asset manifest |
