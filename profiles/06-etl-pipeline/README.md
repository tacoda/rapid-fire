# 06 — Fetch → transform → store

Chain `scrapling` (fetch), `fp` (transform), and `state` (store) into a data pipeline using `fp::pipe`. No custom plumbing code.

## What this proves

fp::pipe chains function calls worker-side. Fetch → extract → truncate → store, all in one call. The data never routes through the caller.

## Workers

- `scrapling` (package://) — web fetching
- `fp` (package://) — data transformation pipelines
- `state` (package://) — result storage
- `cron` (package://) — scheduled fetches
- `pipeline` (custom, path://) — defines the pipe

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 6
iii compose --up

# Run the pipeline manually:
iii call pipeline::run --json '{"url":"https://example.com"}'

# Or wait 30s for the cron-triggered HN fetch:
sleep 30
iii call state::get --json '{"scope":"etl","key":"hn_front_page"}'
```

## Switch

```sh
./switch 06
iii compose --up
```
